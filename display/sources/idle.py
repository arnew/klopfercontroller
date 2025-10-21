# frame_sources/idle.py
import time, math, random

class IdleSource:
    def __init__(self):
        self.name = "idle"
        self.patterns = [
            self.color_wheel,
            self.sine_waves,
            self.cosine_waves
        ]
        self.current_index = 0
        self.next_switch = time.monotonic() + 30
        self.phase = random.random() * 2 * math.pi
        self.dx = random.choice([-1, 1])
        self.dy = random.choice([-1, 1])
        self.fade_progress = 0.0
        self.fading_out = False

    def next_pattern(self):
        self.current_index = (self.current_index + 1) % len(self.patterns)
        self.phase = random.random() * 2 * math.pi
        self.dx = random.choice([-1, 1])
        self.dy = random.choice([-1, 1])
        self.next_switch = time.monotonic() + 30
        self.fading_out = False
        self.fade_progress = 0.0

    def next_frame(self, matrix):
        now = time.monotonic()
        if now > self.next_switch:
            self.next_pattern()

        pattern = self.patterns[self.current_index]
        self.phase += 0.03
        frame = pattern(matrix._matrix_width, matrix._matrix_height, self.phase)

        # fade management
        if self.fading_out:
            self.fade_progress += 0.02
            alpha = 1.0 - min(self.fade_progress, 1.0)
            if self.fade_progress >= 1.0:
                self.fading_out = False
            frame = [(int(r*alpha), int(g*alpha), int(b*alpha)) for (r,g,b) in frame]

        matrix[:] = frame
        matrix.show()

    # ========== patterns ==========

    def color_wheel(self, w, h, phase):
        pixels = []
        for y in range(h):
            for x in range(w):
                i = (x * self.dx + y * self.dy + phase * 10) % 255
                pixels.append(self.wheel(int(i)))
        return pixels

    def sine_waves(self, w, h, phase):
        pixels = []
        for y in range(h):
            for x in range(w):
                r = int((math.sin((x + phase) * 0.3) + 1) * 127)
                g = int((math.sin((y - phase) * 0.4) + 1) * 127)
                b = int((math.sin((x + y) * 0.2 + phase) + 1) * 127)
                pixels.append((r, g, b))
        return pixels

    def cosine_waves(self, w, h, phase):
        pixels = []
        for y in range(h):
            for x in range(w):
                r = int((math.cos((x + phase) * 0.2) + 1) * 127)
                g = int((math.cos((y + phase) * 0.3) + 1) * 127)
                b = int((math.cos((x + y + phase) * 0.4) + 1) * 127)
                pixels.append((r, g, b))
        return pixels

    def wheel(self, pos):
        if pos < 85:
            return (int(pos * 3), int(255 - pos * 3), 0)
        elif pos < 170:
            pos -= 85
            return (int(255 - pos * 3), 0, int(pos * 3))
        else:
            pos -= 170
            return (0, int(pos * 3), int(255 - pos * 3))
