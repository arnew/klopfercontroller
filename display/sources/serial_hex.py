# display/sources/serial_hex.py
import time

class SerialHexSource:
    def __init__(self, width, height, timeout=10.0, name="serial"):
        self.width = width
        self.height = height
        self.timeout = timeout
        self.name = name
        self.last = 0
        self.active = False
        self.buf = bytearray(width * height * 3)

    def handle_hex_line(self, hexstr):
        self.active = True
        self.last = time.monotonic()

        maxpix = self.width * self.height
        for i in range(min(maxpix, len(hexstr)//6)):
            o = i*3
            p = i*6
            r = int(hexstr[p:p+2], 16)
            g = int(hexstr[p+2:p+4], 16)
            b = int(hexstr[p+4:p+6], 16)
            self.buf[o:o+3] = bytes([r,g,b])

    def next_frame(self, matrix):
        if not self.active:
            return
        if time.monotonic() - self.last > self.timeout:
            self.active = False
            return

        for i in range(self.width * self.height):
            o = i*3
            matrix[i] = (self.buf[o], self.buf[o+1], self.buf[o+2])
        matrix.show()

