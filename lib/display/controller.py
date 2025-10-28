# display/controller.py
import time, os
from display.sources.idle import IdleSource
from display.sources.crap import CRAPSource
from display.sources.artnet import ArtNetSource
from display.sources.serial_hex import SerialHexSource
from display.sources.test import TestSource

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
        self.crap = CRAPSource(width=self.width, height=self.height)
        self.artnet = ArtNetSource(width=self.width, height=self.height)
        self.serial = SerialHexSource(width=self.width, height=self.height)
        self.test = TestSource(width=self.width, height=self.height)

        self.sources = [self.crap, self.artnet, self.idle, self.serial]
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
        if self.test.active:
            src = self.test
        elif self.serial.active:
            src = self.serial
        elif self.crap.active:
            src = self.crap
        elif self.artnet.active:
            src = self.artnet
        else:
            src = self.idle

        src.next_frame(self.matrix)

