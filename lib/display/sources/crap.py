# display/sources/crap.py
import time

class CRAPSource:
    def __init__(self, width, height, name="crap", timeout=3.0):
        self.name = name
        self.width = width
        self.height = height
        self.timeout = timeout
        self.last_packet = 0
        self.active = False
        self.buffer = bytearray(width*height*3)

    def handle_packet(self, data, addr):
        size = min(len(data), len(self.buffer))
        self.buffer[:size] = data[:size]
        self.last_packet = time.monotonic()
        self.active = True

    def next_frame(self, matrix):
        if not self.active:
            return
        if time.monotonic() - self.last_packet > self.timeout:
            self.active = False
            return
        for i in range(self.width * self.height):
            o = i*3
            if o+2 < len(self.buffer):
                matrix[i] = (self.buffer[o], self.buffer[o+1], self.buffer[o+2])
        matrix.show()
