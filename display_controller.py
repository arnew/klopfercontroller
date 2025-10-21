import time
import asyncio


class DisplayController:
    def __init__(self, matrix, target_fps=30):
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self.color_offset = 0
        self.active_source = self.idle_animation  # default source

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

    def idle_animation(self):
        """Simple color wheel animation"""
        n = len(self.matrix._mapping)
        for i in range(n):
            color = self.wheel((i * 256 // n) + self.color_offset)
            self.matrix[i] = color
        self.color_offset = (self.color_offset + 1) % 256

    def show_frame(self):
        """Called once per frame to render current state"""
        self.active_source()
        self.matrix.show()

    async def run(self):
        """Main async display loop"""
        print(f"DisplayController: Running at {self.target_fps} FPS")
        while True:
            start = time.monotonic()
            self.show_frame()
            elapsed = time.monotonic() - start
            await asyncio.sleep(max(0, self.frame_time - elapsed))
