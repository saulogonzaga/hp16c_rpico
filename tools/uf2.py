"""Cria e verifica a imagem completa de 2 MiB do RPI_PICO, MicroPython 1.27.0."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
from urllib.request import urlopen
import sys
from littlefs import LittleFS

ROOT = Path(__file__).resolve().parents[1]
URL = "https://micropython.org/resources/firmware/RPI_PICO-20251209-v1.27.0.uf2"
SHA = "7942ec963839ecd827887393020e73e6355647a79bc8737bbed7a1ed77145ce9"
SIZE = 2 * 1024 * 1024
START = SIZE - 1408 * 1024
MAGIC = (0x0A324655, 0x9E5D5157, 0x2000)
END = pack("<I", 0x0AB16F30)
BASE = 0x10000000
FAMILY = 0xE48BFF56


def unpack(data, limit):
    image = bytearray(b"\xff" * limit)
    assert len(data) % 512 == 0
    for pos in range(0, len(data), 512):
        block = data[pos:pos + 512]
        h = unpack_from("<8I", block)
        assert h[:3] == MAGIC and block[-4:] == END and h[7] == FAMILY
        assert h[4:7] == (256, pos // 512, len(data) // 512)
        addr = h[3] - BASE
        assert 0 <= addr <= limit - 256 and addr % 256 == 0
        image[addr:addr + 256] = block[32:288]
    return image


def build(firmware, display):
    if sha256(firmware).hexdigest() != SHA:
        raise ValueError("Verifique a versão do MicroPython")
    config = dict(block_size=4096, block_count=352, read_size=32, prog_size=256)
    fs = LittleFS(**config)
    files = {name: (ROOT / "firmware" / name).read_bytes()
             for name in ("main.py", "calc.py", display.lower() + ".py")}
    setting = b'SCREEN = "NV3007"'
    assert files["main.py"].count(setting) == 1
    files["main.py"] = files["main.py"].replace(setting, ('SCREEN = "%s"' % display).encode())
    for name, data in sorted(files.items()):
        with fs.open(name, "wb") as f:
            f.write(data)
    fs.unmount()
    image = unpack(firmware, START) + fs.context.buffer
    assert len(image) == SIZE
    out = bytearray()
    for i in range(0, SIZE, 256):
        out += pack("<8I", *MAGIC, BASE + i, 256, i // 256, SIZE // 256, FAMILY)
        out += image[i:i + 256] + bytes(220) + END
    check = unpack(out, SIZE)
    assert check == image
    fs.context.buffer[:] = check[START:]
    fs.mount()
    for name, data in files.items():
        with fs.open(name, "rb") as f:
            assert f.read() == data
    target = ROOT / ("Pico-16C-NV3007.uf2" if display == "NV3007" else "Pico-16C.uf2")
    target.write_bytes(out)
    print(target, sha256(out).hexdigest())


if __name__ == "__main__":
    base = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urlopen(URL).read()
    for profile in ("NV3007", "SSD1306"):
        build(base, profile)
