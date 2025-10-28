# display/sources/serial_hex.py
import time

class TestSource:
    def __init__(self, width, height, timeout=10.0, name="test"):
        self.width = width
        self.height = height
        self.timeout = timeout
        self.rate = width*height/(timeout-1)
        self.name = name
        self.last = 0
        self.active = False
        self.buf = bytearray(width * height * 3)
    
    def trigger(self):
        print("test triggered")
        self.active = True
        self.last = time.monotonic()


    def next_frame(self, matrix):
        if not self.active:
            return
        advance = time.monotonic() - self.last

        for i in range(self.width*self.height):
            matrix[i] = (255,255,255) if i < advance*self.rate else (0,0,0)
        matrix.show()

        if advance > self.timeout:
            print("test done")
            self.active = False
            return



