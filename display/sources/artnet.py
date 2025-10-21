# display/sources/artnet.py
import time, os

class ArtNetSource:
    def __init__(self, width, height, name="artnet"):
        self.name = name
        self.width = width
        self.height = height
        self.active = False
        self.last_packet = 0
        self.timeout = 3.0
        self.buffer = bytearray(width*height*3)
        self.channel_offset = int(os.getenv("ARTNET_CHANNEL_OFFSET") or "0")

    def handle_packet(self, data, addr):
        if not data.startswith(b"Art-Net"):
            return
        payload = data[18:]  # skip header
        start = self.channel_offset
        end = min(start + len(self.buffer), len(payload))
        self.buffer[:end-start] = payload[start:end]
        self.last_packet = time.monotonic()
        self.active = True

    def next_frame(self, matrix):
        if not self.active:
            return
        if time.monotonic() - self.last_packet > self.timeout:
            self.active = False
            return
        for i in range(self.width*self.height):
            o = i*3
            if o+2 < len(self.buffer):
                matrix[i] = (self.buffer[o], self.buffer[o+1], self.buffer[o+2])
        matrix.show()
