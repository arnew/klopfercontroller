# display/sources/marquee.py
# Improved marquee with robust glyph handling, precomputed columns, correct initialization,
# fallback to tiny column font, and debug printing.

import time
import os

DEBUG_FONT = False  # set True for glyph debug output on REPL

# Optional adafruit bitmap font support - used if present and fonts loaded
try:
    from adafruit_bitmap_font import bitmap_font
    BITMAP_FONT_AVAILABLE = True
except Exception:
    BITMAP_FONT_AVAILABLE = False

# Simple fallback 5px column font (column-major bytes, LSB = top)
FALLBACK_FONT = {
    'height': 5,
    'data': {
        ' ': (3, [0x00,0x00,0x00]),
        'A': (5, [0x1E,0x05,0x05,0x05,0x1E]),
        'B': (4, [0x1F,0x15,0x15,0x0A]),
        'C': (4, [0x0E,0x11,0x11,0x11]),
        'D': (4, [0x1F,0x11,0x11,0x0E]),
        'E': (4, [0x1F,0x15,0x15,0x11]),
        'F': (4, [0x1F,0x05,0x05,0x01]),
        'G': (4, [0x0E,0x11,0x15,0x1D]),
        'H': (4, [0x1F,0x04,0x04,0x1F]),
        'I': (1, [0x1F]),
        'J': (3, [0x10,0x10,0x0F]),
        'K': (4, [0x1F,0x04,0x0A,0x11]),
        'L': (4, [0x1F,0x10,0x10,0x10]),
        'M': (5, [0x1F,0x02,0x04,0x02,0x1F]),
        'N': (5, [0x1F,0x02,0x04,0x08,0x1F]),
        'O': (4, [0x0E,0x11,0x11,0x0E]),
        'P': (4, [0x1F,0x05,0x05,0x02]),
        'Q': (4, [0x0E,0x11,0x19,0x1E]),
        'R': (4, [0x1F,0x05,0x0D,0x12]),
        'S': (4, [0x12,0x15,0x15,0x09]),
        'T': (5, [0x01,0x01,0x1F,0x01,0x01]),
        'U': (4, [0x0F,0x10,0x10,0x0F]),
        'V': (5, [0x07,0x08,0x10,0x08,0x07]),
        'W': (5, [0x1F,0x08,0x04,0x08,0x1F]),
        'X': (5, [0x11,0x0A,0x04,0x0A,0x11]),
        'Y': (5, [0x01,0x02,0x1C,0x02,0x01]),
        'Z': (5, [0x11,0x13,0x15,0x19,0x11]),
        '0': (4, [0x0E,0x11,0x11,0x0E]),
        '1': (3, [0x00,0x1F,0x00]),
        '2': (4, [0x19,0x15,0x15,0x12]),
        '3': (4, [0x11,0x15,0x15,0x0A]),
        '4': (4, [0x07,0x04,0x04,0x1F]),
        '5': (4, [0x17,0x15,0x15,0x09]),
        '6': (4, [0x0E,0x15,0x15,0x09]),
        '7': (4, [0x01,0x01,0x1D,0x03]),
        '8': (4, [0x0A,0x15,0x15,0x0A]),
        '9': (4, [0x02,0x15,0x15,0x0E]),
        '.': (1, [0x10]),
        ':': (1, [0x0A]),
        '-': (3, [0x04,0x04,0x04]),
        '_': (3, [0x10,0x10,0x10]),
        # add more if you like...
    }
}


class MarqueeSource:
    def __init__(self, name="marquee", font_paths=None, matrix=None):
        self.name = name
        self.queue = []
        self.current = None  # dict with columns[], width, height, color, speed
        self.scroll_x = 0
        self._last_ts = time.monotonic()
        self.matrix = matrix
        self.fonts = {}
        self.font_paths = font_paths or {}

        if BITMAP_FONT_AVAILABLE:
            # attempt to load provided font paths
            for size, path in (self.font_paths or {}).items():
                if not path:
                    continue
                try:
                    f = bitmap_font.load_font(path)
                    self.fonts[int(size)] = f
                    print("Marquee: loaded font size", size, "path", path)
                except Exception as e:
                    print("Marquee: failed to load", path, e)

    # Public API: queue text for marquee (font_height best-effort)
    def queue_text(self, text, font_height=5, color=(255,255,255), speed=30):
        # normalize to str
        if not isinstance(text, str):
            text = str(text)
        item = {'text': text, 'height': font_height, 'color': color, 'speed': float(speed)}
        self.queue.append(item)
        # if idle, start immediately
        if not self.current:
            self._start_next()

    def has_text(self):
        return self.current is not None or bool(self.queue)

    def _start_next(self):
        if not self.queue:
            self.current = None
            return
        item = self.queue.pop(0)
        # build columns
        cols, height = self._build_columns_for_text(item['text'], item['height'], item['color'])
        item['columns'] = cols
        item['col_width'] = len(cols)
        item['height_actual'] = height
        # start off right edge
        item['scroll_x'] = self.matrix._matrix_width
        item['last_ts'] = time.monotonic()
        self.current = item

    def _build_columns_for_text(self, text, requested_height, color):
        """
        Returns (columns_list, height)
        columns_list: list of integer column bytes (LSB = top pixel)
        """
        cols = []
        # try to select largest font <= requested_height
        if BITMAP_FONT_AVAILABLE and self.fonts:
            # pick best font size
            sizes = sorted(self.fonts.keys())
            chosen = None
            for s in reversed(sizes):
                if s <= requested_height:
                    chosen = s
                    break
            if chosen is None:
                chosen = sizes[0]
            font = self.fonts[chosen]
            # load glyphs to make sure bitmap accessible
            try:
                font.load_glyphs(text)
            except Exception:
                # ignore if can't load
                pass
            # bounding height
            try:
                _, fh, _, _ = font.get_bounding_box()
            except Exception:
                fh = chosen
            for ch in text:
                code = ord(ch)
                try:
                    glyph = font.get_glyph(code)
                except Exception:
                    glyph = None
                if glyph is None:
                    # fallback single-space column
                    cols.extend([0] * 2)
                    cols.append(0)  # spacing
                    continue
                # attempt to extract column-major bytes from glyph.bitmap heuristically
                try:
                    gw = glyph.width
                    gh = glyph.height
                    rows = []
                    # glyph.bitmap is typically a sequence of rows (integers)
                    bm = glyph.bitmap
                    # build rows if possible
                    for y in range(gh):
                        try:
                            rows.append(bm[y])
                        except Exception:
                            # sometimes glyph.bitmap is a packed bytearray; attempt slicing
                            rows.append(0)
                    # build columns
                    for gx in range(gw):
                        col = 0
                        for gy in range(gh):
                            bit = 0
                            try:
                                # heuristic 1: rows[y] >> (gw-1-gx)
                                if (rows[gy] >> (gw-1-gx)) & 1:
                                    bit = 1
                            except Exception:
                                try:
                                    if (rows[gy] >> gx) & 1:
                                        bit = 1
                                except Exception:
                                    bit = 0
                            if bit:
                                col |= (1 << gy)
                        cols.append(col)
                    # inter-character spacing
                    cols.append(0)
                except Exception as e:
                    # fallback to ascii column map if glyph processing failed
                    if DEBUG_FONT:
                        print("Glyph extraction failed for", ch, "err", e)
                    up = ch.upper()
                    glyphinfo = FALLBACK_FONT['data'].get(up)
                    if glyphinfo:
                        w, gcols = glyphinfo
                        cols.extend(gcols)
                        cols.append(0)
                    else:
                        cols.extend([0,0,0])
        else:
            # bitmap font not available: use fallback ascii-only font
            for ch in text:
                up = ch.upper()
                glyphinfo = FALLBACK_FONT['data'].get(up)
                if glyphinfo:
                    w, gcols = glyphinfo
                    cols.extend(gcols)
                    cols.append(0)
                else:
                    # unknown char: 3 blank columns
                    cols.extend([0,0,0])
        # height is either requested font height or fallback height
        height = requested_height
        # clamp height to matrix height
        if height > self.matrix._matrix_height:
            height = self.matrix._matrix_height
        return cols, height

    def next_frame(self, matrix):
        # if nothing queued, return quickly
        if not self.current:
            if self.queue:
                self._start_next()
            else:
                return

        now = time.monotonic()
        dt = now - self.current['last_ts']
        self.current['last_ts'] = now

        # update scroll
        self.current['scroll_x'] -= self.current['speed'] * dt

        # clear
        matrix.fill((0,0,0))

        cols = self.current['columns']
        ph = self.current['height_actual']
        x0 = int(self.current['scroll_x'])

        # draw each column
        for ci, col in enumerate(cols):
            dx = x0 + ci
            if dx < 0 or dx >= matrix._matrix_width:
                continue
            for bit in range(ph):
                if (col >> bit) & 1:
                    y = (matrix._matrix_height - ph) // 2 + bit
                    if 0 <= y < matrix._matrix_height:
                        # compute linear index and set pixel
                        matrix[dx + y * matrix._matrix_width] = self.current.get('color', (255,255,255))

        # finished? move to next
        if x0 + len(cols) < 0:
            self.current = None
            if self.queue:
                self._start_next()
        # update last-update for timeout logic if needed
        # don't call matrix.show() here; controller will call show() after next_frame
