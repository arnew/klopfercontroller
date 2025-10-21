# display/controller.py
import time, os
from display.sources.idle import IdleSource
from display.sources.marquee import MarqueeSource
from display.sources.crap import CRAPSource
from display.sources.artnet import ArtNetSource
from display.sources.testpattern import TestPatternSource

class DisplayController:
    def __init__(self, matrix, target_fps=30, font_paths=None):
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self.width = matrix._matrix_width
        self.height = matrix._matrix_height
        self.font_paths = font_paths or {}
        self.last_frame = 0

        # Prepare sources
        self.idle = IdleSource()
        self.marquee = MarqueeSource(font_paths=self.font_paths, matrix=matrix)
        self.crap = CRAPSource(width=self.width, height=self.height)
        self.artnet = ArtNetSource(width=self.width, height=self.height)
        self.testpattern = TestPatternSource()

        self.sources = [self.crap, self.artnet, self.marquee, self.idle]
        self.by_name = {s.name: s for s in self.sources}

    def add_marquee_text(self, text, color=(255,255,255)):
        self.marquee.queue_text(text, font_height=self.height, color=color)

    def handle_crap_packet(self, data, addr):
        self.crap.handle_packet(data, addr)

    def handle_artnet_packet(self, data, addr):
        self.artnet.handle_packet(data, addr)

    def update(self):
        now = time.monotonic()
        if now - self.last_frame < self.frame_time:
            return
        self.last_frame = now

        # Choose which source to render
        src = None
        if self.crap.active:
            src = self.crap
        elif self.artnet.active:
            src = self.artnet
        elif self.marquee.has_text():
            src = self.marquee
        else:
            src = self.idle

        src.next_frame(self.matrix)
