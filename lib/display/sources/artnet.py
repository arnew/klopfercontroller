import time, os, struct

class ArtNetSource:
    def __init__(self, width, height, name="artnet"):
        self.name = name
        self.width = width
        self.height = height
        self.active = False
        self.last_packet = 0
        self.timeout = 3.0
        self.buffer = bytearray(width * height * 3)

        # Configurable offset and universe selection
        self.universe = int(os.getenv("ARTNET_UNIVERSE") or "0")
        self.channel_offset = int(os.getenv("ARTNET_CHANNEL_OFFSET") or "0")

    def handle_packet(self, data, addr):
        """Parse incoming Art-Net packets and extract the correct universe data."""
        # minimal validation
        if not data.startswith(b"Art-Net"):
            return

        # Unpack header according to Art-Net v4 spec
        # https://art-net.org.uk/structure/streaming-packets/artdmx-packet-definition/
        try:
            op_code = struct.unpack_from("<H", data, 8)[0]
            # OpDmx == 0x5000
            if op_code != 0x5000:
                return

            # Extract protocol version (not used) and sequence
            # Universe is little endian at offset 14
            universe = struct.unpack_from("<H", data, 14)[0]

            # Skip unrelated universes
            if universe != self.universe:
                return

            # DMX payload starts at byte 18
            payload = data[18:]
            start = self.channel_offset
            end = min(start + len(self.buffer), len(payload))

            # Copy valid data portion
            if end > start:
                self.buffer[:end - start] = payload[start:end]

            self.last_packet = time.monotonic()
            self.active = True

        except Exception as e:
            print("ArtNet parse error:", e)

    def next_frame(self, matrix):
        """Convert the buffered RGB data into pixels on the matrix."""
        if not self.active:
            return

        # Timeout handling
        if time.monotonic() - self.last_packet > self.timeout:
            self.active = False
            return

        # Write pixels directly
        buf = self.buffer
        count = self.width * self.height
        for i in range(count):
            o = i * 3
            if o + 2 < len(buf):
                matrix[i] = (buf[o], buf[o + 1], buf[o + 2])

        matrix.show()
