import time
import asyncio
import struct


class FrameSource:
    """Base class for any visual source (animation, stream, text, etc.)."""

    def __init__(self, name, priority, timeout=0):
        self.name = name
        self.priority = priority
        self.timeout = timeout
        self.last_update = 0
        self.active = False

    def update(self):
        """Update internal state before render."""
        pass

    def render(self, matrix):
        """Render a frame into the matrix."""
        pass

    def activate(self):
        self.last_update = time.monotonic()
        self.active = True

    def deactivate(self):
        self.active = False

    def is_alive(self):
        if self.timeout <= 0:
            return True
        return (time.monotonic() - self.last_update) < self.timeout


# --- Idle colorwheel animation ---

class IdleSource(FrameSource):
    def __init__(self):
        super().__init__("idle", priority=0)
        self.offset = 0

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
            color = self.wheel((i * 256 // n) + self.offset)
            matrix[i] = color
        self.offset = (self.offset + 1) % 256


# --- CRAP streaming source ---

class CRAPSource(FrameSource):
    """
    Custom Advanced video stReAming Protocol (CRAP):
    - 3 bytes per pixel (RGB)
    - organized row by row
    """

    def __init__(self, width, height, timeout=3.0):
        super().__init__("crap", priority=2, timeout=timeout)
        self.width = width
        self.height = height
        self.frame = bytearray(width * height * 3)

    def feed(self, data):
        """Accept incoming UDP data and mark source active."""
        if len(data) < len(self.frame):
            return  # ignore malformed packet
        self.frame[:] = data[: len(self.frame)]
        self.last_update = time.monotonic()
        self.active = True

    def render(self, matrix):
        n = self.width * self.height
        buf = self.frame
        for i in range(n):
            r = buf[i * 3]
            g = buf[i * 3 + 1]
            b = buf[i * 3 + 2]
            matrix[i] = (r, g, b)


# --- Marquee placeholder (future) ---

class MarqueeSource(FrameSource):
    def __init__(self):
        super().__init__("marquee", priority=1, timeout=30)
        self.text_queue = []

    def add_text(self, text):
        self.text_queue.append(text)
        self.last_update = time.monotonic()
        self.active = True

    def render(self, matrix):
        # Placeholder: fill green if text queued
        color = (0, 255, 0) if self.text_queue else (0, 0, 0)
        matrix.fill(color)
        if self.text_queue and time.monotonic() - self.last_update > 5:
            self.text_queue.pop(0)
        if not self.text_queue:
            self.active = False


# --- DisplayController orchestrates sources ---

class DisplayController:
    def __init__(self, matrix, target_fps=30):
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps

        # Source registry
        self.sources = [
            IdleSource(),
            MarqueeSource(),
            CRAPSource(width=matrix._matrix_width, height=matrix._matrix_height)
        ]
        self.active_source = self.sources[0]

    def get_active_source(self):
        """Return highest priority active source."""
        alive = [s for s in self.sources if s.is_alive()]
        if not alive:
            return self.sources[0]
        return max(alive, key=lambda s: s.priority)

    def set_crap_frame(self, data):
        for s in self.sources:
            if isinstance(s, CRAPSource):
                s.feed(data)

    def add_marquee_text(self, text):
        for s in self.sources:
            if isinstance(s, MarqueeSource):
                s.add_text(text)

    async def run(self):
        print(f"DisplayController running at {self.target_fps} FPS")
        while True:
            start = time.monotonic()
            src = self.get_active_source()
            if src != self.active_source:
                print(f"Switching source: {self.active_source.name} → {src.name}")
                self.active_source.deactivate()
                src.activate()
                self.active_source = src
            src.render(self.matrix)
            self.matrix.show()
            elapsed = time.monotonic() - start
            await asyncio.sleep(max(0, self.frame_time - elapsed))
