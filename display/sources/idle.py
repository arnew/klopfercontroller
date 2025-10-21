# display/sources/idle.py
import math, time, random

class IdleSource:
    def __init__(self, name="idle", cycle_time=15.0):
        self.name = name
        self.modes = [self._color_wheel, self._plasma, self._waves]
        self.mode = 1
        self.cycle_time = cycle_time
        self.last_switch = time.monotonic()
        self.t = 0

    def next_frame(self, matrix):
        now = time.monotonic()
        if now - self.last_switch > self.cycle_time:
            self.mode = (self.mode + 1) % len(self.modes)
            self.last_switch = now
        self.modes[self.mode](matrix)
        matrix.show()

    def _wheel(self, pos):
        pos = pos % 255
        if pos < 85:
            return (pos*3, 255-pos*3, 0)
        elif pos < 170:
            pos -= 85
            return (255-pos*3, 0, pos*3)
        else:
            pos -= 170
            return (0, pos*3, 255-pos*3)

    def _color_wheel(self, matrix):
        self.t += 1
        for i in range(len(matrix._mapping)):
            hue = (i*4 + int(self.t)) & 255
            matrix[i] = self._wheel(hue)

    def _plasma(self, matrix):
        self.t += 0.08
        w, h = matrix._matrix_width, matrix._matrix_height
        for y in range(h):
            for x in range(w):
                v = math.sin(x/2 + self.t) + math.cos(y/3 + self.t)
                c = int((v+2)*64)
                matrix[y*w+x] = (c, 255-c, (c//2))

    def _waves(self, matrix):
        self.t += 0.1
        w, h = matrix._matrix_width, matrix._matrix_height
        for y in range(h):
            for x in range(w):
                v = int((math.sin(x/2+self.t)+math.cos(y/2+self.t))*127+128)
                matrix[y*w+x] = (v, v//2, 255-v)
