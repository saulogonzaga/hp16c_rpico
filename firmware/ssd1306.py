"""Alternativa OLED I2C do protótipo inicial."""
import sys
import framebuf
from machine import Pin, I2C

SDA, SCL = (8, 9) if sys.platform == "esp32" else (16, 17)
ADDRESS = 0x3C


class Display:
    def __init__(self):
        self.bus = I2C(0, sda=Pin(SDA), scl=Pin(SCL), freq=400000)
        self.data = bytearray(1025)
        self.data[0] = 0x40
        self.fb = framebuf.FrameBuffer(memoryview(self.data)[1:], 128, 64, framebuf.MONO_VLSB)
        self.small = framebuf.FrameBuffer(bytearray(64), 64, 8, framebuf.MONO_VLSB)
        self.command(0xAE, 0xD5, 0x80, 0xA8, 63, 0xD3, 0, 0x40, 0x8D, 0x14,
                     0x20, 0, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0x80, 0xD9, 0xF1,
                     0xDB, 0x30, 0xA4, 0xA6, 0xAF)

    def command(self, *args):
        self.bus.writeto(ADDRESS, bytes((0,) + args))

    def draw(self, c):
        if not c.on:
            self.command(0xAE)
            return
        fb = self.fb
        fb.fill(0)
        fb.text(c.status(), 0, 0)
        fb.text(("C" if c.flags[4] else " ") + ("V" if c.flags[5] else " "), 112, 0)
        fb.hline(0, 11, 128, 1)
        text = c.display()
        if c.msg or c.edit:
            for i in range(3):
                fb.text(text[i * 16:i * 16 + 16], 0, 16 + 10 * i)
        else:
            end = len(text) - c.window
            part = text[max(0, end - 8):end]
            self.small.fill(0)
            self.small.text(part, 64 - 8 * len(part), 0)
            for x in range(64):
                for y in range(8):
                    if self.small.pixel(x, y):
                        fb.fill_rect(x * 2, 17 + y * 2, 2, 2, 1)
            if end > 8:
                fb.text("<", 0, 35)
            if c.window:
                fb.text(">", 120, 35)
            if len(text) > 8:
                fb.text("%d-%d/%d" % (c.window + len(part), c.window + 1, len(text)), 24, 35)
        fb.hline(0, 47, 128, 1)
        label = c.shift or c.pending or ("PRGM" if c.edit else ("RUN" if c.running else "Y"))
        fb.text(label, 0, 53)
        if label == "Y":
            val = c.fmt(c.s[1])[-14:]
            fb.text(val, 128 - 8 * len(val), 53)
        self.command(0xAF, 0x21, 0, 127, 0x22, 0, 7)
        self.bus.writeto(ADDRESS, self.data)
