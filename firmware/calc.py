"""Calculadora RPN para MicroPython e CPython. Pilha na ordem X, Y, Z, T."""

DIGITS = "0123456789ABCDEF"
BASES = {"HEX": 16, "DEC": 10, "OCT": 8, "BIN": 2}
MODES = ("1C", "2C", "UNS")
# A tecla ENTER ocupa duas alturas. A segunda posição não tem contato.
KEYS = (
    "A B C D E F 7 8 9 / "
    "GSB GTO HEX DEC OCT BIN 4 5 6 * "
    "R/S SST RDN SWAP BSP ENTER 1 2 3 - "
    "ON f g STO RCL _ 0 . CHS +"
).split()
GOLD = (
    "SL SR RL RR RLn RRn MASKL MASKR RMD XOR "
    "XRI I SHOWH SHOWD SHOWO SHOWB SB CB B? AND "
    "IND INDEX CLPRG CLREG PREFIX WINDOW 1C 2C UNS NOT "
    "OFF f g WSIZE FLOAT _ MEM STATUS EEX OR"
).split()
BLUE = (
    "LJ ASR RLC RRC RLCn RRCn #B ABS DBLR DBL/ "
    "RTN LBL DSZ ISZ SQRT INV SF CF F? DBL* "
    "PRGM BST RUP PSE CLX LASTX X<=Y X<0 X>Y X>0 "
    "OFF f g LEFT RIGHT _ X!=Y X!=0 X=Y X=0"
).split()
ARGS = ("STO", "RCL", "GSB", "GTO", "LBL", "SF", "CF", "F?", "WINDOW", "FLOAT")
LIMIT = 203


def signed(n, bits, mode):
    if mode == "UNS" or not (n >> (bits - 1)):
        return n
    return n - (1 << bits) + (mode == "1C")


def quotient(y, x):
    # A divisão inteira trunca em direção a zero, inclusive com 64 bits.
    q = abs(y) // abs(x)
    return -q if (y < 0) != (x < 0) else q


def root(n):
    if n < 0:
        raise ValueError("RAIZ NEGATIVA")
    if not n:
        return 0
    r = n
    while True:
        t = (r + n // r) // 2
        if t >= r:
            return r
        r = t


def digits(n, base):
    if base == 10:
        return str(n)
    return {16: hex, 8: oct, 2: bin}[base](n)[2:].upper()


class Calc:
    def __init__(self):
        self.bits = 16
        self.base = 16
        self.mode = "2C"
        self.s = [0] * 4
        self.last = 0
        self.reg = [0] * 16
        self.index = 0
        self.flags = [False] * 6  # 3 = zeros à esquerda, 4 = carry, 5 = overflow
        self.fp = None
        self.entry = ""
        self.lift = False
        self.shift = self.pending = self.msg = ""
        self.window = 0
        self.on = True
        self.program = []
        self.pc = 0
        self.edit = self.running = self.paused = False
        self.calls = []

    @property
    def mask(self):
        return (1 << self.bits) - 1

    def value(self, raw):
        return raw if self.fp is not None else signed(raw, self.bits, self.mode)

    def encode(self, n, width=None):
        mask = (1 << (width or self.bits)) - 1
        return (n - (self.mode == "1C" and n < 0)) & mask

    def fits(self, n):
        if self.mode == "UNS":
            return 0 <= n <= self.mask
        half = 1 << (self.bits - 1)
        return -half + (self.mode == "1C") <= n < half

    def fmt(self, raw, base=None):
        b = base or self.base
        if self.fp is not None:
            return ("%." + str(self.fp) + "f") % raw if abs(raw) < 1e10 else "%.6e" % raw
        if b == 10:
            if self.mode == "1C" and raw == self.mask:
                return "-0"
            return str(self.value(raw))
        text = digits(raw, b)
        if self.flags[3]:
            text = "0" * (len(digits(self.mask, b)) - len(text)) + text
        return text

    def display(self):
        if self.msg:
            return self.msg
        if self.edit:
            step = self.program[self.pc - 1] if self.pc else ""
            return "%03d  %s" % (self.pc, step)
        return self.entry or self.fmt(self.s[0])

    def status(self):
        if self.fp is None:
            name = {16: "HEX", 10: "DEC", 8: "OCT", 2: "BIN"}[self.base]
            return "%s %02d %s" % (name, self.bits, self.mode)
        return "FLOAT %d" % self.fp

    def push(self, raw):
        if self.lift:
            self.s = [raw] + self.s[:3]
        else:
            self.s[0] = raw
        self.lift = True

    def finish(self, result, count=1):
        if self.fp is not None:
            if not (-3.4e38 <= result <= 3.4e38):
                raise ValueError("FORA DA FAIXA")
        self.last = self.s[0]
        self.s = [result] + self.s[count:] + [self.s[3]] * (count - 1)

    def enter_text(self, text):
        # Só modifica a pilha depois de validar a entrada completa.
        if self.fp is not None:
            if len(text) > 18:
                raise ValueError("ENTRADA LONGA")
            raw = float(text.rstrip("+-").rstrip("E"))
            if not -3.4e38 <= raw <= 3.4e38:
                raise ValueError("FORA DA FAIXA")
        else:
            n = int(text, self.base)
            if len(text) > 65 or (not self.fits(n) if self.base == 10 else n > self.mask):
                raise ValueError("FORA DA FAIXA")
            raw = self.mask if self.mode == "1C" and n == 0 and text.startswith("-") else self.encode(n)
        if not self.entry:
            self.push(raw)
        self.entry = text
        self.s[0] = raw

    def change_format(self, places):
        if places is not None and places > 9:
            raise ValueError("PRECISAO 0-9")
        values = self.s + [self.last] + self.reg
        if self.fp is None and places is not None:
            values = [float(self.value(v)) for v in values]
        if self.fp is not None and places is None:
            if not all(self.fits(int(v)) for v in values):
                raise ValueError("FORA DA FAIXA")
            values = [self.encode(int(v)) for v in values]
        self.s, self.last, self.reg = values[:4], values[4], values[5:]
        self.fp = places

    def arithmetic(self, op):
        a, b, z, t = self.s
        x, y = self.value(a), self.value(b)
        if op in ("/", "RMD", "DBL/", "DBLR") and not x:
            raise ValueError("DIVISAO POR ZERO")
        if self.fp is not None:
            if op == "+":
                n = y + x
            elif op == "-":
                n = y - x
            elif op == "*":
                n = y * x
            elif op == "/":
                n = y / x
            else:
                raise ValueError("MODO INTEIRO")
            self.finish(n, 2)
            return
        w, m = self.bits, self.mask
        if op == "DBL*":
            full = self.encode(y * x, 2 * w)
            self.last = a
            self.s = [full >> w, full & m, z, t]
            return
        if op in ("DBL/", "DBLR"):
            # DBL* deixa a metade alta em X. Após digitar o divisor, fica em Y.
            y = signed((b << w) | z, 2 * w, self.mode)
        if op == "+":
            n, carry = y + x, a + b > m
        elif op == "-":
            n, carry = y - x, b < a
        elif op == "*":
            n, carry = y * x, a * b > m
        else:
            q = quotient(y, x)
            r = y - q * x
            n, carry = (r if op in ("RMD", "DBLR") else q), r != 0
        self.flags[4], self.flags[5] = carry, not self.fits(n)
        if self.mode == "1C" and op in ("+", "-"):
            total = b + (a if op == "+" else m ^ a)
            raw = (total & m) + (total >> w)
        else:
            raw = self.encode(n)
        self.finish(raw, 3 if op in ("DBL/", "DBLR") else 2)

    def bitop(self, op):
        if self.fp is not None:
            raise ValueError("MODO INTEIRO")
        x, y = self.s[:2]
        w, m = self.bits, self.mask
        if op in ("AND", "OR", "XOR"):
            self.finish({"AND": x & y, "OR": x | y, "XOR": x ^ y}[op], 2)
        elif op == "NOT":
            self.finish(m ^ x)
        elif op == "#B":
            self.finish(bin(x).count("1"))
        elif op == "LJ":
            n = w - len(bin(x)[2:]) if x else 0
            self.finish(x << n)
            self.push(n)
        elif op in ("MASKL", "MASKR"):
            if x > w:
                raise ValueError("MASCARA > WSIZE")
            self.finish(((1 << x) - 1) << (w - x if op == "MASKL" else 0))
        elif op in ("SB", "CB", "B?"):
            if x >= w:
                raise ValueError("BIT INVALIDO")
            if op == "B?":
                self.test(bool(y & (1 << x)))
            else:
                self.finish(y | (1 << x) if op == "SB" else y & ~(1 << x), 2)
        elif op in ("SL", "SR", "ASR"):
            if op == "SL":
                result, carry = (x << 1) & m, x >> (w - 1)
            else:
                sign = x & (1 << (w - 1)) if op == "ASR" else 0
                result, carry = (x >> 1) | sign, x & 1
            self.flags[4] = bool(carry)
            self.finish(result)
        elif op in ("RL", "RR", "RLC", "RRC", "RLn", "RRn", "RLCn", "RRCn"):
            multi, through = op.endswith("n"), "C" in op
            v, n = (y, x) if multi else (x, 1)
            c = self.flags[4]
            for _ in range(n % (w + through) or (w + through if n else 0)):
                left = op[1] == "L"
                out = v >> (w - 1) if left else v & 1
                new = c if through else out
                v = ((v << 1) & m) | new if left else (v >> 1) | (new << (w - 1))
                c = out
            self.flags[4] = bool(c)
            self.finish(v, 2 if multi else 1)
        else:
            raise ValueError("TECLA INVALIDA")

    def test(self, condition):
        if self.running:
            if not condition:
                self.pc += 1
        else:
            self.msg = "SIM" if condition else "NAO"

    def execute(self, op, arg=""):
        a, b, z, t = self.s
        x, y = self.value(a), self.value(b)
        if op in DIGITS and len(op) == 1:
            if DIGITS.index(op) >= self.base:
                raise ValueError("DIGITO INVALIDO")
            self.enter_text(self.entry + op)
            return
        if op == ".":
            if self.fp is None:
                self.window = 0
            elif "." not in self.entry and "E" not in self.entry:
                self.enter_text((self.entry or "0") + ".")
            return
        if op == "EEX":
            if self.fp is None:
                raise ValueError("USE FLOAT")
            if "E" not in self.entry:
                self.enter_text((self.entry or "1") + "E")
            return
        if op == "CHS" and self.entry and self.base == 10 and (self.fp is not None or self.mode != "UNS"):
            head, sep, tail = self.entry.partition("E")
            s = tail if sep else head
            self.enter_text((head + sep if sep else "") + (s[1:] if s.startswith("-") else "-" + s))
            return
        if op == "BSP" and len(self.entry) > 1 and self.entry[:-1] != "-":
            self.enter_text(self.entry[:-1])
            return
        if op in ("LEFT", "RIGHT", "WINDOW"):
            if op == "WINDOW":
                self.window = int(arg, 16) * 8
            else:
                self.window = max(0, self.window + (1 if op == "LEFT" else -1))
            self.window = min(self.window, max(0, len(self.display()) - 1))
            return
        if op.startswith("SHOW"):
            self.msg = self.fmt(a, {"H": 16, "D": 10, "O": 8, "B": 2}[op[-1]])
            return
        if op == "STATUS":
            self.msg = self.status() + " " + "".join(str(int(v)) for v in self.flags)
            return
        if op == "MEM":
            self.msg = "%d LIVRES 16 REG" % (LIMIT - len(self.program))
            return
        self.entry = ""
        old_lift = self.lift
        self.lift = True
        if op in BASES:
            if self.fp is not None:
                self.change_format(None)
            self.base = BASES[op]
            self.lift = old_lift
        elif op == "FLOAT":
            self.change_format(int(arg, 16))
            self.base = 10
            self.lift = old_lift
        elif op in MODES:
            if self.fp is not None:
                raise ValueError("MODO INTEIRO")
            self.mode = op
            self.lift = old_lift
        elif op == "WSIZE":
            if self.fp is not None or a > 64:
                raise ValueError("WSIZE 1-64")
            self.bits = a or 64
            self.s = [v & self.mask for v in (b, z, t, t)]
            self.last &= self.mask
            self.reg = [v & self.mask for v in self.reg]
        elif op == "ENTER":
            self.push(a)
            self.lift = False
        elif op in ("BSP", "CLX"):
            self.s[0] = 0.0 if self.fp is not None else 0
            self.lift = False
        elif op == "SWAP":
            self.s[:2] = [b, a]
        elif op == "RDN":
            self.s = [b, z, t, a]
        elif op == "RUP":
            self.s = [t, a, b, z]
        elif op == "LASTX":
            self.lift = old_lift
            self.push(self.last)
        elif op == "CLREG":
            self.reg = [0] * 16
            self.index = 0
        elif op in ("STO", "RCL"):
            if arg == "I":
                if op == "STO":
                    self.index = int(x)
                else:
                    self.lift = old_lift
                    self.push(float(self.index) if self.fp is not None else self.encode(self.index))
            else:
                i = self.index if arg == "IND" else int(arg, 16)
                if not 0 <= i < 16:
                    raise ValueError("INDICE INVALIDO")
                if op == "STO":
                    self.reg[i] = a
                else:
                    self.lift = old_lift
                    self.push(self.reg[i])
        elif op == "XRI":
            if not 0 <= self.index < 16:
                raise ValueError("INDICE INVALIDO")
            self.reg[self.index], self.s[0] = a, self.reg[self.index]
        elif op in ("I", "INDEX"):
            self.s[0], self.index = (float(self.index) if self.fp is not None else self.encode(self.index)), int(x)
        elif op == "IND":
            if not 0 <= self.index < 16:
                raise ValueError("INDICE INVALIDO")
            self.lift = old_lift
            self.push(self.reg[self.index])
        elif op in ("SF", "CF", "F?"):
            i = int(arg, 16)
            if i > 5:
                raise ValueError("FLAG 0-5")
            if op == "F?":
                self.test(self.flags[i])
            else:
                self.flags[i] = op == "SF"
            self.lift = old_lift
        elif op in ("+", "-", "*", "/", "RMD", "DBL*", "DBLR", "DBL/"):
            self.arithmetic(op)
        elif op in ("CHS", "ABS"):
            n = -x if op == "CHS" else abs(x)
            if self.fp is not None:
                self.finish(n)
            else:
                self.flags[5] = not self.fits(n)
                self.finish(a ^ self.mask if op == "CHS" and self.mode == "1C" else self.encode(n))
        elif op == "SQRT":
            if x < 0:
                raise ValueError("RAIZ NEGATIVA")
            self.finish(x ** 0.5 if self.fp is not None else root(x))
        elif op == "INV":
            if not x:
                raise ValueError("DIVISAO POR ZERO")
            self.finish(1 / x if self.fp is not None else self.encode(quotient(1, x)))
        elif op in ("DSZ", "ISZ"):
            self.index += 1 if op == "ISZ" else -1
            self.test(self.index != 0)
        elif op.startswith("X") and op != "XOR":
            self.test({"X<=Y": x <= y, "X>Y": x > y, "X!=Y": x != y, "X=Y": x == y,
                           "X<0": x < 0, "X>0": x > 0, "X!=0": x != 0, "X=0": x == 0}[op])
        elif op in ("GTO", "GSB"):
            label = "LBL " + arg
            if label not in self.program:
                raise ValueError("SEM ROTULO")
            if op == "GSB":
                if self.running:
                    if len(self.calls) >= 16:
                        raise ValueError("MUITAS CHAMADAS")
                    self.calls.append(self.pc)
                self.running = True
            self.pc = self.program.index(label) + 1
        elif op == "RTN":
            if self.calls:
                self.pc = self.calls.pop()
            else:
                self.pc = 0
                self.running = False
        elif op == "R/S":
            self.running = not self.running
        elif op == "PSE":
            self.paused = self.running
        elif op != "LBL":
            self.bitop(op)

    def tick(self):
        """Uma instrução por vez, para que R/S possa interromper laços."""
        if self.pc >= len(self.program):
            self.pc = 0
            self.calls = []
            self.running = False
            return
        parts = self.program[self.pc].split()
        self.pc += 1
        running = self.running
        self.running = True
        try:
            self.execute(*parts)
            self.running = self.running and running
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            self.msg = str(exc) or "ERRO"
            self.running = False
        if self.pc >= len(self.program):
            self.pc = 0
            self.running = False
            self.calls = []

    def press(self, key):
        if key == "ON":
            self.on = not self.on
            self.running = False
            self.msg = self.pending = self.shift = ""
            return
        if not self.on or key not in KEYS or key == "_":
            return
        if self.running:
            self.running = False
            return
        self.msg = ""
        if key in ("f", "g"):
            self.shift = "" if self.shift == key else key
            return
        pos = KEYS.index(key)
        op = {"f": GOLD, "g": BLUE}.get(self.shift, KEYS)[pos]
        self.shift = ""
        if op not in ("LEFT", "RIGHT"):
            self.window = 0
        if op == "PREFIX" or (self.pending and op == "BSP"):
            self.pending = ""
            return
        arg = ""
        if self.pending:
            prev, self.pending = self.pending, ""
            if prev in ("STO", "RCL") and key in ("R/S", "SST"):
                arg = "IND" if key == "R/S" else "I"
            elif len(op) == 1 and op in DIGITS:
                arg = op
            else:
                self.msg = "ARGUMENTO INVALIDO"
                return
            op = prev
        elif op in ARGS:
            self.pending = op
            return
        if op == "PRGM":
            self.edit = not self.edit
            self.entry = ""
            self.calls = []
            if not self.edit:
                self.pc = 0
        elif op == "CLPRG":
            self.pc = 0
            self.calls = []
            if self.edit:
                self.program = []
        elif op == "BST":
            self.pc = max(0, self.pc - 1)
        elif op == "SST":
            if self.edit:
                self.pc = (self.pc + 1) % (len(self.program) + 1)
            else:
                self.tick()
        elif self.edit:
            if op == "BSP":
                if self.pc:
                    self.pc -= 1
                    self.program.pop(self.pc)
            elif len(self.program) < LIMIT:
                self.program.insert(self.pc, (op + " " + arg).strip())
                self.pc += 1
            else:
                self.msg = "MEMORIA CHEIA"
        else:
            try:
                self.execute(op, arg)
            except (ValueError, OverflowError, ZeroDivisionError) as exc:
                self.msg = str(exc) or "ERRO"
