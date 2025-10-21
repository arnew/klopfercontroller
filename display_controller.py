# display_controller.py
# DisplayController with sources: Idle, Marquee (bitmap-font), CRAP multi-client (round-robin)
# Priority: ARTNET (handled in network manager as CRAP-like) > CRAP > Marquee > Idle

import time
import asyncio
import os

# Try optional adafruit bitmap font
try:
    import adafruit_bitmap_font.bitmap_font as bitmap_font
    BITMAP_FONT_AVAILABLE = True
except Exception:
    BITMAP_FONT_AVAILABLE = False

# Settings from environment (settings.toml)
ENABLE_CRAP = os.getenv("ENABLE_CRAP", "true").lower() in ("1", "true", "yes")
ENABLE_ARTNET = os.getenv("ENABLE_ARTNET", "false").lower() in ("1", "true", "yes")
ENABLE_MARQUEE = os.getenv("ENABLE_MARQUEE", "true").lower() in ("1", "true", "yes")
ENABLE_IDLE = os.getenv("ENABLE_IDLE", "true").lower() in ("1", "true", "yes")

CRAP_TIMEOUT = float(os.getenv("CRAP_TIMEOUT", "3.0"))
CRAP_ROTATE_SECONDS = float(os.getenv("CRAP_ROTATE_SECONDS", "30.0"))
DISPLAY_FPS = int(os.getenv("FPS", "30"))

# -------------------
# Small fallback font (monospace) for ASCII if bitmap_font isn't available
# Each glyph: (width, [column bytes]) column-major LSB = top pixel
# This contains digits/uppercase/basic - extend as needed
FALLBACK_FONT_5 = {
    'height': 5,
    'data': {
        ' ': (3, [0x00,0x00,0x00]),
        'A': (5, [0x1E,0x05,0x05,0x05,0x1E]),
        'B': (4, [0x1F,0x15,0x15,0x0A]),
        'C': (4, [0x0E,0x11,0x11,0x11]),
        '0': (4, [0x0E,0x11,0x11,0x0E]),
        '1': (3, [0x00,0x1F,0x00]),
        '2': (4, [0x19,0x15,0x15,0x12]),
        '3': (4, [0x11,0x15,0x15,0x0A]),
        '-': (3, [0x04,0x04,0x04]),
        ':': (1, [0x0A]),
        '.': (1, [0x10]),
        '/': (3, [0x10,0x08,0x06]),
        # Add more characters as needed...
    }
}


# -------------------
# Frame source base
class FrameSource:
    def __init__(self, name, priority, timeout=0):
        self.name = name
        self.priority = priority
        self.timeout = timeout
        self.last_update = 0.0
        self.active = False

    def activate(self):
        self.last_update = time.monotonic()
        self.active = True

    def deactivate(self):
        self.active = False

    def is_alive(self):
        if self.timeout <= 0:
            return self.active
        return (time.monotonic() - self.last_update) < self.timeout

    def feed(self, *args, **kwargs):
        """Feed data into source (e.g., UDP payload)"""
        self.last_update = time.monotonic()
        self.active = True

    def render(self, matrix):
        """Render into matrix (override)"""
        pass


# -------------------
# Idle color wheel
class IdleSource(FrameSource):
    def __init__(self):
        super().__init__("idle", priority=0, timeout=0.0)
        self.offset = 0
        if not ENABLE_IDLE:
            self.active = False
        else:
            self.active = True

    def wheel(self, pos):
        pos = pos % 255
        if pos < 85:
            return (pos * 3, 255 - pos * 3, 0)
        elif pos < 170:
            pos -= 85
            return (255 - pos * 3, 0, pos * 3)
        else:
            pos -= 170
            return (0, pos * 3, 255 - pos * 3)

    def render(self, matrix):
        n = len(matrix._mapping)
        for i in range(n):
            matrix[i] = self.wheel((i * 256 // max(1, n)) + self.offset)
        self.offset = (self.offset + 1) % 256
        self.last_update = time.monotonic()
        self.active = True


# -------------------
# CRAPSource: track multiple clients, keep latest frame per client, rotate
class CRAPSource(FrameSource):
    def __init__(self, width, height, timeout=CRAP_TIMEOUT, rotate_seconds=CRAP_ROTATE_SECONDS):
        super().__init__("crap", priority=2, timeout=timeout)
        self.width = width
        self.height = height
        self.rotate_seconds = rotate_seconds
        self.clients = {}  # addr -> {'frame': bytearray, 'last_ts': float}
        self.active_client = None
        self._last_rotate = time.monotonic()
        if not ENABLE_CRAP:
            self.active = False

    def feed_client(self, addr, frame_bytes):
        # Expect frame_bytes length >= width*height*3
        expected = self.width * self.height * 3
        if len(frame_bytes) < expected:
            # Ignore partial frames
            return False
        # copy into new bytearray
        buf = bytearray(frame_bytes[:expected])
        self.clients[addr] = {'frame': buf, 'last_ts': time.monotonic()}
        # mark active
        self.active = True
        self.last_update = time.monotonic()
        if self.active_client is None:
            self.active_client = addr
            self._last_rotate = time.monotonic()
        return True

    def _purge_stale(self):
        now = time.monotonic()
        remove = []
        for k, v in self.clients.items():
            if now - v['last_ts'] > self.timeout:
                remove.append(k)
        for k in remove:
            del self.clients[k]
            if self.active_client == k:
                self.active_client = None

    def _rotate_if_needed(self):
        now = time.monotonic()
        if not self.clients:
            self.active_client = None
            return
        if self.active_client not in self.clients or (now - self._last_rotate) >= self.rotate_seconds:
            # choose another client (round-robin deterministic order)
            keys = sorted(self.clients.keys())
            if self.active_client in keys:
                idx = keys.index(self.active_client)
                idx = (idx + 1) % len(keys)
            else:
                idx = 0
            self.active_client = keys[idx]
            self._last_rotate = now

    def render(self, matrix):
        # purge stale
        self._purge_stale()
        if not self.clients:
            self.active = False
            return
        self._rotate_if_needed()
        if self.active_client:
            frame = self.clients[self.active_client]['frame']
            # frame order is row-major R G B
            w,h = self.width, self.height
            idx = 0
            for y in range(h):
                for x in range(w):
                    r = frame[idx]; g = frame[idx+1]; b = frame[idx+2]
                    # index mapping to matrix linear
                    matrix[x + y * w] = (r, g, b)
                    idx += 3
            self.last_update = time.monotonic()
            self.active = True


# -------------------
# Marquee source using adafruit_bitmap_font when available
class MarqueeSource(FrameSource):
    def __init__(self, font_path_5=None, font_path_10=None, font_path_16=None):
        super().__init__("marquee", priority=1, timeout=30.0)
        self.queue = []  # list of (text, font_size, color, speed_px_per_s)
        self.scroll_x = 0.0
        self.current = None
        self._last_ts = time.monotonic()
        # Try to load fonts if available (fonts should be placed under /fonts/)
        self.fonts = {}
        if BITMAP_FONT_AVAILABLE:
            try:
                if font_path_5:
                    self.fonts[5] = bitmap_font.load_font(font_path_5)
                if font_path_10:
                    self.fonts[10] = bitmap_font.load_font(font_path_10)
                if font_path_16:
                    self.fonts[16] = bitmap_font.load_font(font_path_16)
            except Exception as e:
                print("Error loading fonts: ", e)
                # ignore font load errors; fallback below
                #self.fonts = {}
        # fallback tiny internal font
        self.fallback = FALLBACK_FONT_5
        print(self.fonts)

    def queue_text(self, text, font_height=5, color=(255,255,255), speed=30):
        self.queue.append({'text': text, 'height': font_height, 'color': color, 'speed': speed})
        if not self.current:
            self._start_next()
        self.active = True
        self.last_update = time.monotonic()

    def _start_next(self):
        if not self.queue:
            self.current = None
            return
        self.current = self.queue.pop(0)
        # pre-render to a column buffer (list of columns where each column is list of bools)
        self._render_current_to_columns()
        # start x at width (right off-screen)
        self.scroll_x = None
        self._last_ts = time.monotonic()

    def _render_current_to_columns(self):
        """Create column-major pixel data for the current text using a loaded font or fallback"""
        text = self.current['text']
        h = self.current['height']
        cols = []
        # Try bitmap_font path
        if BITMAP_FONT_AVAILABLE and h in self.fonts:
            font = self.fonts[h]
            # load glyphs used
            try:
                font.load_glyphs(text)
                _, fh, _, _ = font.get_bounding_box()
                # glyph extraction: font.get_glyph returns a Glyph with bitmap rows accessible
                for ch in text:
                    glyph = font.get_glyph(ord(ch))
                    if glyph is None:
                        # spacing
                        for _ in range(1):
                            cols.append(0)
                        continue
                    # glyph.bitmap is sequence of bytes where each byte is a row? we attempt column extraction
                    # safest approach: iterate x across glyph.width and build column bytes
                    gw = glyph.width
                    # glyph.bitmap is a bytearray or memoryview, row-major; we will transform to columns
                    # create rows list
                    rows = []
                    for y in range(fh):
                        try:
                            rows.append(glyph.bitmap[y])
                        except Exception:
                            # fallback: no row-level access: fallback to empty glyph
                            rows.append(0)
                    # rows[y] is integer bit-row across glyph.width LSB=left? -- uncertain across fonts
                    # best-effort: treat rows[y] as left-to-right bits; build columns by checking each bit idx
                    for gx in range(gw):
                        col = 0
                        for y in range(min(h, fh)):
                            # check bit at position gw-1-gx or gx depending on encoding; we'll try both by heuristics
                            bit = (rows[y] >> gx) & 1
                            if bit:
                                col |= (1 << y)
                        cols.append(col)
                    # add 1 px spacing
                    cols.append(0)
            except Exception:
                cols = []
        # fallback: simple ASCII columns from FALLBACK_FONT_5
        if not cols:
            # build from fallback
            for ch in text:
                ch = ch.upper()
                glyph = self.fallback['data'].get(ch)
                if glyph is None:
                    glyph_w = 3
                    glyph_cols = [0x00] * glyph_w
                else:
                    glyph_w, glyph_cols = glyph
                for c in glyph_cols:
                    cols.append(c)
                cols.append(0)  # spacing
        # store columns and height
        self.current['columns'] = cols
        self.current['col_width'] = len(cols)
        self.current['height'] = h

    def render(self, matrix):
        if not self.current:
            return
        now = time.monotonic()
        dt = now - self._last_ts
        self._last_ts = now
        speed = self.current.get('speed', 5)  # px/sec
        if self.scroll_x is None:
            # initialize off-screen start
            self.scroll_x = matrix._matrix_width
        self.scroll_x -= speed * dt
        # clear frame
        matrix.fill((0,0,0))
        cols = self.current['columns']
        ph = self.current['height']
        # draw columns at integer offset
        x0 = int(self.scroll_x)
        for ci, col in enumerate(cols):
            dx = x0 + ci
            if dx < 0 or dx >= matrix._matrix_width:
                continue
            # draw each bit row within font height
            for bit in range(ph):
                if (col >> bit) & 1:
                    # vertical center
                    y = (matrix._matrix_height - ph) // 2 + bit
                    if 0 <= y < matrix._matrix_height:
                        matrix[dx + y * matrix._matrix_width] = self.current.get('color', (255,255,255))
        # finished?
        if x0 + len(cols) < 0:
            # move to next queued text
            self.current = None
            self._start_next()
            if not self.current:
                self.active = False
        self.last_update = time.monotonic()


# -------------------
# DisplayController orchestrates sources and scheduling
class DisplayController:
    def __init__(self, matrix, target_fps=DISPLAY_FPS, font_paths=None):
        """
        matrix: Klopferlight Matrix instance
        font_paths: dict {5:'/fonts/font5.bdf', 10:'', 16:''}
        """
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        print(font_paths)

        # prepare sources
        self.idle = IdleSource() if ENABLE_IDLE else None
        self.marquee = MarqueeSource(
            font_path_5=(font_paths.get(5) if font_paths else None),
            font_path_10=(font_paths.get(10) if font_paths else None),
            font_path_16=(font_paths.get(16) if font_paths else None),
        ) if ENABLE_MARQUEE else None
        # CRAP width/height uses matrix sizes
        self.crap = CRAPSource(width=self.matrix._matrix_width, height=self.matrix._matrix_height) if ENABLE_CRAP else None

        # priority order for selection: highest priority value
        self.sources = []
        for s in (self.idle, self.marquee, self.crap):
            if s:
                self.sources.append(s)

        # quick name->source map
        self.by_name = {s.name: s for s in self.sources}

    def add_marquee_text(self, text, font_h=5, color=(255,255,255), speed=5):
        if self.marquee:
            self.marquee.queue_text(text, font_height=font_h, color=color, speed=speed)

    def set_crap_frame(self, addr, data):
        """Feed a CRAP frame for client addr (addr can be (ip,port) or str)."""
        if not self.crap:
            return False
        return self.crap.feed_client(addr, data)

    def get_active_source(self):
        # choose highest priority alive source (ARTNET handled same as CRAP upstream)
        alive = [s for s in self.sources if s.active or s.is_alive()]
        if not alive:
            return self.idle if self.idle else None
        # choose by priority value
        return max(alive, key=lambda s: s.priority)

    async def run(self):
        print("DisplayController: running at", self.target_fps, "FPS")
        while True:
            start = time.monotonic()
            src = self.get_active_source()
            if src is None:
                # nothing active: clear
                self.matrix.fill((0,0,0))
            else:
                # render active source
                src.render(self.matrix)
            # push full frame to hardware
            self.matrix.show()
            elapsed = time.monotonic() - start
            await asyncio.sleep(max(0, self.frame_time - elapsed))
