# display/sources/testpattern.py
import time

class TestPatternSource:
    def __init__(self, name="testpattern"):
        self.name = name
        self.t = 0

    def next_frame(self, matrix):
        self.t += 1
        w, h = matrix._matrix_width, matrix._matrix_height
        for y in range(h):
            for x in range(w):
                matrix[y*w+x] = ((x*32)%256, (y*32)%256, (self.t*8)%256)
        matrix.show()
