import time

class Display:
    def __init__(self, matrix, target_fps=30):
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self._running = True
        self._last = time.monotonic()

    def fill(self, color):
        self.matrix.fill(color)
        self.matrix.show()

    def run(self):
        """Continuous refresh loop, intended for core 1."""
        print("Display thread running")
        while self._running:
            now = time.monotonic()
            if now - self._last >= self.frame_time:
                self.matrix.show()
                self._last = now
            time.sleep(0.001)

    def stop(self):
        self._running = False
