"""NV3007 de 2,79", SPI0 no RP2040, 428 x 142 em paisagem."""
import framebuf
import time
from machine import Pin, SPI
from struct import pack

# Ajustes de montagem. GP22 fornece apenas o sinal de controle de BL.
FLIP = False
BGR = False
SPI_HZ = 20_000_000
W, H = 428, 142
Y0 = 12 if FLIP else 14
MADCTL = (0xA0 if FLIP else 0x60) | (8 if BGR else 0)


def rgb(r, g, b):
    # FrameBuffer usa little-endian. O TFT recebe o byte mais significativo antes.
    c = (r >> 3 << 11) | (g >> 2 << 5) | (b >> 3)
    return (c >> 8) | ((c & 255) << 8)


BG = rgb(7, 17, 23)
BAR = rgb(16, 34, 43)
EDGE = rgb(47, 74, 82)
MINT = rgb(162, 252, 214)
WHITE = rgb(233, 243, 246)
GOLD = rgb(255, 184, 67)
BLUE = rgb(100, 203, 255)
MUTED = rgb(151, 180, 188)
SEGMENTS = {
    "0": 0x3f, "1": 0x06, "2": 0x5b, "3": 0x4f, "4": 0x66,
    "5": 0x6d, "6": 0x7d, "7": 0x07, "8": 0x7f, "9": 0x6f,
    "A": 0x77, "B": 0x7c, "C": 0x39, "D": 0x5e, "E": 0x79,
    "F": 0x71, "-": 0x40,
}


class Display:
    def __init__(self):
        self.bl = Pin(22, Pin.OUT, value=0)
        self.cs = Pin(17, Pin.OUT, value=1)
        self.dc = Pin(20, Pin.OUT, value=1)
        reset = Pin(21, Pin.OUT, value=1)
        self.spi = SPI(0, baudrate=SPI_HZ, polarity=0, phase=0, bits=8,
                       sck=Pin(18), mosi=Pin(19), miso=Pin(16))
        time.sleep_ms(10)
        reset(0)
        time.sleep_ms(30)
        reset(1)
        time.sleep_ms(150)
        self.init_panel()
        # Um único buffer reutilizado nas três faixas, em vez de 121552 bytes.
        self.buf = bytearray(W * 70 * 2)
        self.strip = memoryview(self.buf)[:W * 36 * 2]
        self.fb = framebuf.FrameBuffer(self.buf, W, 70, framebuf.RGB565)
        self.glyph = framebuf.FrameBuffer(bytearray(8), 8, 8, framebuf.MONO_HLSB)
        self.previous = [None] * 3
        self.on = False

    def send(self, command, data=None):
        self.cs(0)
        try:
            self.dc(0)
            self.spi.write(bytes((command,)))
            if data is not None:
                self.dc(1)
                self.spi.write(data)
        finally:
            self.cs(1)

    def registers(self, addr, values):
        for value in values:
            self.send(addr, bytes((value,)))
            addr += 1

    def init_panel(self):
        # Valores do painel de 2,79", distintos dos do painel de 1,65".
        # Mapa de registradores e referências em MONTAGEM-NV3007.md.
        self.send(0xff, b'\xa5')
        self.registers(0x9a, (8, 8, 0xb0, 0x16, 0xc4))
        self.send(0x8f, b'\x55\x04')
        self.registers(0x83, (0x7b, 0x90, 0x33))
        gamma = (0, 2, 4, 7, 5, 2, 0x21, 0x23, 0x3a, 8, 0x13, 0x13, 0x29, 0x31, 15, 0)
        self.registers(0x60, gamma)
        self.registers(0x70, gamma)
        self.send(0x50, b'\x00')
        self.registers(0x52, (0xd6, 8, 8, 0x1e, 0x1c))
        self.send(0xa0, b'\x2b\x24\x00')
        self.registers(0xa1, (0x87, 0x86))
        self.registers(0xa5, (0, 0, 0, 0x36, 0x7e, 0x7e))
        self.registers(0xb9, (0x85, 0x84, 0x83, 0x82, 0x81, 0x80, 1, 2, 0, 0, 0, 0x33, 0x7e, 0x7e))
        for reg, start in ((0xc8, 0x68), (0xcd, 0x6c)):
            self.send(reg, b'\x33\x33')
            self.registers(reg + 1, range(start, start + 4))
        for i, v in enumerate((0x67, 0x6b, 0x68, 0x6c)):
            self.send(0xab + i, bytes((3, v)))
        self.registers(0xb3, (0, 0, 0, 0x32, 0x7e, 0x7e))
        self.send(0xe0, b'\x00')
        self.send(0xe1, b'\x03\x0f')
        self.registers(0xe2, (4, 1, 14, 1, 0x19, 16, 16))
        self.registers(0xea, (0x12, 0xd0, 4, 7, 7, 9, 0xd0, 14))
        self.send(0xf9, b'\x17')
        self.send(0xf2, b'\x2c\x1b\x0b\x20')
        self.send(0xe9, b'\x29')
        self.send(0xec, b'\x04')
        self.send(0x35, b'\x00')
        self.send(0x44, b'\x00\x10')
        self.send(0x46, b'\x10')
        self.send(0xff, b'\x00')
        self.send(0x3a, b'\x05')
        self.send(0x36, bytes((MADCTL,)))
        self.send(0x11)
        time.sleep_ms(150)

    def flush(self, y):
        data = self.buf if y == 36 else self.strip
        self.send(0x2a, pack(">HH", 0, W - 1))
        self.send(0x2b, pack(">HH", Y0 + y, Y0 + y + len(data) // (W * 2) - 1))
        self.send(0x2c, data)

    def label(self, text, x, y, color, size=2):
        for ch in text:
            if ch != " ":
                self.glyph.fill(0)
                self.glyph.text(ch, 0, 0, 1)
                for row in range(8):
                    for col in range(8):
                        if self.glyph.pixel(col, row):
                            self.fb.fill_rect(x + col * size, y + row * size, size, size, color)
            x += size * 8

    def number(self, text):
        pitch = min(40, 400 // len(text))

        thick = 6 if pitch >= 32 else 4
        width = pitch - thick - (4 if pitch >= 24 else 3)
        half = thick // 2
        x = W - 12 - pitch * len(text)
        for ch in text:
            mask = SEGMENTS[ch]
            for bit, y in ((1, 9), (64, 35), (8, 61)):
                if mask & bit:
                    for j in range(half):
                        dx = half - j + 1
                        length = width - 2 * dx
                        self.fb.hline(x + dx, y - half + j, length, MINT)
                        self.fb.hline(x + dx, y + half - j - 1, length, MINT)
            for bit, dx, y in ((32, 0, 9), (2, width, 9), (16, 0, 35), (4, width, 35)):
                if mask & bit:
                    for j in range(half):
                        dy = half - j + 1
                        self.fb.vline(x + dx - half + j, y + dy, 26 - 2 * dy, MINT)
                        self.fb.vline(x + dx + half - j - 1, y + dy, 26 - 2 * dy, MINT)
            x += pitch

    def draw(self, c):
        if not c.on:
            self.bl(0)
            self.send(0x28)
            self.previous = [None] * 3
            self.on = False
            return
        prefix = c.shift or c.pending or ("PRGM" if c.edit else "RUN" if c.running else "")
        header = (c.status(), prefix, c.flags[4], c.flags[5])
        if self.previous[0] != header:
            self.fb.fill(BAR)
            self.fb.hline(0, 35, W, EDGE)
            self.label(header[0], 12, 10, WHITE)
            self.label(prefix, 196, 10, GOLD if prefix != "g" else BLUE)
            for i, ch in enumerate("CV"):
                x = 344 + i * 40
                self.fb.fill_rect(x, 5, 30, 25, GOLD if header[i + 2] else BG)
                self.label(ch, x + 7, 10, BG if header[i + 2] else MUTED)
            self.flush(0)
            self.previous[0] = header

        text = c.display()
        numeric = not c.edit and bool(text) and all(ch in SEGMENTS for ch in text)
        y = c.fmt(c.s[1])
        footer = ("Y", y if len(y) <= 22 else "<" + y[-21:])
        if numeric:
            count = 16 if len(text) > 20 or c.base == 2 else 20
            end = len(text) - min(c.window, len(text) - 1)
            start = max(0, end - count)
            if start or end < len(text):
                footer = ("X", "%s %d-%d / %d %s" % ("<" if start else " ",
                          len(text) - start, len(text) - end + 1, len(text),
                          ">" if end < len(text) else " "))
            text = text[start:end]
        middle = (text, numeric, bool(c.msg))
        if self.previous[1] != middle:
            self.fb.fill(BG)
            if numeric:
                self.number(text)
            else:
                color = GOLD if c.msg else WHITE
                if len(text) > 25:
                    for i in range(3):
                        self.label(text[i * 25:i * 25 + 25], 12, 5 + 21 * i, color)
                else:
                    size = min(5, 400 // (8 * max(1, len(text))))
                    self.label(text, W - 12 - len(text) * size * 8, 35 - size * 4, color, size)
            self.flush(36)
            self.previous[1] = middle
        if self.previous[2] != footer:
            self.fb.fill(BAR)
            self.fb.hline(0, 0, W, EDGE)
            self.label(footer[0], 12, 11, BLUE)
            self.label(footer[1], W - 12 - len(footer[1]) * 16, 11, MUTED)
            self.flush(106)
            self.previous[2] = footer
        if not self.on:
            self.send(0x29)
            time.sleep_ms(20)
            self.bl(1)
            self.on = True

    def test_pattern(self):
        # A moldura de um pixel ajuda a verificar os deslocamentos do painel.
        for y in (0, 36, 106):
            self.fb.fill(BG)
            if y == 36:
                for i, col in enumerate((0x00f8, 0xe007, 0x1f00)):
                    self.fb.fill_rect(4 + i * 140, 0, 140, 70, col)
            else:
                self.label("NV3007   428 x 142" if y == 0 else "  R        G        B", 19, 10, WHITE)
                self.fb.hline(0, 0 if y == 0 else 35, W, WHITE)
            for x in (0, W - 1):
                self.fb.vline(x, 0, 70, WHITE)
            self.flush(y)
        self.previous = [None] * 3
