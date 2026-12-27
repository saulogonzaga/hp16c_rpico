"""Entrada para o Pico (RP2040) e ESP32-S3 DevKitC-1 com MicroPython."""
import gc
import os
import json
import select
import sys
import time
from machine import Pin
from calc import Calc, KEYS

# O construtor de UF2 seleciona o perfil da imagem.
SCREEN = "NV3007"

if sys.platform == "esp32":
    if "ESP32S3" not in os.uname().machine.upper().replace("-", ""):
        raise RuntimeError("Pinagem apenas para ESP32-S3. Confira o modelo da placa.")
    ROWS = (4, 5, 6, 7)
    COLS = (10, 11, 12, 13, 14, 15, 16, 17, 18, 21)
    SCREEN = "SSD1306"
else:
    ROWS = (2, 3, 4, 5)
    COLS = tuple(range(6, 16))


if SCREEN == "NV3007":
    from nv3007 import Display
else:
    from ssd1306 import Display

TIMEOUT = 180000


class Keyboard:
    def __init__(self):
        self.rows = [Pin(n, Pin.IN) for n in ROWS]
        self.cols = [Pin(n, Pin.IN, Pin.PULL_UP) for n in COLS]
        self.sample = None
        self.changed = time.ticks_ms()
        self.ready = True

    def scan(self):
        found = None
        for i, row in enumerate(self.rows):
            # Só uma linha ativa, em nível baixo. As demais ficam em alta impedância.
            row.init(Pin.OUT, value=0)
            time.sleep_us(8)
            for j, col in enumerate(self.cols):
                if not col.value():
                    found = KEYS[i * 10 + j] if found is None else "_"
            row.init(Pin.IN)
        return found

    def read(self):
        sample = self.scan()
        now = time.ticks_ms()
        if sample != self.sample:
            self.changed = now
            self.sample = sample
        elif time.ticks_diff(now, self.changed) >= 20:
            if sample is None:
                self.ready = True
            elif self.ready:
                self.ready = False
                if sample != "_":
                    return sample


STATE = "16c-state.json"


def restore():
    calc = Calc()
    try:
        with open(STATE) as f:
            values = json.load(f)
        (calc.bits, calc.base, calc.mode, calc.fp, calc.s, calc.last, calc.reg,
         calc.index, calc.flags, calc.program) = values
        calc.lift = True
        calc.status()
        calc.display()
    except OSError:
        pass  # Primeira inicialização
    except (TypeError, KeyError, ValueError, IndexError):
        return Calc()
    return calc


def save(c):
    # LittleFS faz a troca de arquivo atomicamente. Só grava ao desligar por ON.
    try:
        with open(STATE + ".tmp", "w") as f:
            json.dump([c.bits, c.base, c.mode, c.fp, c.s, c.last, c.reg,
                       c.index, c.flags, c.program], f)
        os.rename(STATE + ".tmp", STATE)
    except OSError as error:
        print("Falha ao salvar a memoria.", error)


def serial_keys(poller):
    if poller.poll(0):
        char = sys.stdin.read(1)
        if char in ("\r", "\n", " "):
            return "ENTER" if char != "\n" else None
        mapped = {"h": "HEX", "d": "DEC", "o": "OCT", "b": "BIN", "p": "ON",
                  "s": "STO", "r": "RCL", "n": "CHS", "\x08": "BSP", "\x7f": "BSP"}
        return mapped.get(char, char if char in KEYS or char == "!" else None)


def main():
    c = restore()
    poller = select.poll()
    poller.register(sys.stdin, select.POLLIN)
    kb = Keyboard()
    gc.collect()
    try:
        display = Display()
    except OSError:
        display = None
        print("Erro ao iniciar", SCREEN, "Saida por USB.")
    last = time.ticks_ms()
    refresh = True
    while True:
        k = kb.read() or serial_keys(poller)
        now = time.ticks_ms()
        if k == "!" and c.on and display and SCREEN == "NV3007":
            display.test_pattern()
            last = now
            refresh = False
            continue
        if k:
            c.press(k)
            if k == "ON" and not c.on:
                save(c)
            last = now
            refresh = True
        elif c.running:
            for _ in range(8):
                c.tick()
                if not c.running or c.paused:
                    break
            if c.paused:
                c.paused = False
                refresh = True
            last = now
            refresh = refresh or not c.running
        elif c.on and time.ticks_diff(now, last) >= TIMEOUT:
            c.press("ON")
            refresh = True
        if refresh:
            print(c.status(), c.display(), c.pending, c.shift, "ON" if c.on else "OFF")
            if display:
                try:
                    display.draw(c)
                except OSError:
                    display = None
                    print("Falha no visor", SCREEN, "Saida por USB.")
            if c.running and not k:
                time.sleep_ms(700)
            gc.collect()
            refresh = False
        time.sleep_ms(4 if c.on else 25)


main()
