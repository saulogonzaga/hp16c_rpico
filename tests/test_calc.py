import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from calc import Calc, KEYS, BLUE, GOLD, root, signed


def run(seq, c=None):
    c = c or Calc()
    for key in seq.split():
        assert key in KEYS, key
        c.press(key)
    for i in range(500):
        if not c.running:
            return c
        c.tick()
    raise AssertionError("Programa não terminou")


class Core(unittest.TestCase):
    def test_layout(self):
        self.assertEqual([len(k) for k in (KEYS, BLUE, GOLD)], [40] * 3)
        self.assertEqual(len(set(KEYS) - {"_"}), 39)

    def test_stack(self):
        c = run("1 ENTER 2 ENTER 3 ENTER 4")
        self.assertEqual(c.s, [4, 3, 2, 1])
        self.assertEqual(run("RDN", c).s, [3, 2, 1, 4])
        self.assertEqual(run("g RDN SWAP -", c).s, [1, 2, 1, 1])
        self.assertEqual(run("g ENTER", c).s, [3, 1, 2, 1])

    def test_enter_and_lift(self):
        self.assertEqual(run("2 ENTER ENTER + *").s[0], 8)
        self.assertEqual(run("2 ENTER 3 + 4 * DEC").display(), "20")
        self.assertEqual(run("2 ENTER 3 g BSP 5 +").s[0], 7)

    def test_conversion(self):
        c = run("F F ENTER 1 + DEC")
        self.assertEqual(c.display(), "256")
        self.assertEqual(run("OCT", c).display(), "400")
        self.assertEqual(run("BIN", c).display(), "100000000")
        self.assertEqual(run("HEX", c).display(), "100")

    def test_signed(self):
        c = run("8 f STO F F DEC")
        self.assertEqual(c.display(), "-1")
        self.assertEqual(run("f 1", c).display(), "-0")
        self.assertEqual(run("f 3", c).display(), "255")
        self.assertEqual(run("f 2 HEX 8 0 DEC", c).display(), "-128")

    def test_all_widths(self):
        for bits in range(1, 65):
            c = run("DEC " + " ".join(str(bits)) + " f STO HEX f 3")
            self.assertEqual(c.bits, bits)
            run("0 f - ENTER 1 +", c)
            self.assertEqual(c.s[0], 0)
            self.assertTrue(c.flags[4] and c.flags[5])
            self.assertEqual(signed(1 << (bits - 1), bits, "2C"), -(1 << (bits - 1)))

    def test_carry_overflow(self):
        c = run("8 f STO 7 F ENTER 1 +")
        self.assertEqual(c.flags[4:], [False, True])
        self.assertEqual(c.s[0], 128)
        c = run("8 f STO F F ENTER 1 +")
        self.assertEqual(c.flags[4:], [True, False])
        self.assertEqual(c.s[0], 0)

    def test_end_around(self):
        self.assertEqual(run("8 f STO f 1 F E ENTER 2 +").s[0], 1)
        self.assertEqual(run("8 f STO f 1 5 ENTER 5 -").s[0], 255)

    def test_long_division(self):
        c = run("0 f STO f 3 " + "F " * 16 + "ENTER 3 /")
        self.assertEqual(c.s[0], 0x5555555555555555)
        self.assertEqual(run("DEC 7 CHS ENTER 3 /").display(), "-2")
        self.assertEqual(run("DEC 7 CHS ENTER 3 f 9").display(), "-1")

    def test_error_preserves_operands(self):
        c = run("5 ENTER 0 /")
        self.assertEqual(c.msg, "DIVISAO POR ZERO")
        self.assertEqual(c.s[:2], [0, 5])
        self.assertEqual(run("g BSP 1 /", c).s[0], 5)

    def test_bitwise(self):
        for op, expect in (("*", 0x30), ("+", 0xFC), ("/", 0xCC)):
            self.assertEqual(run("F 0 ENTER 3 C f " + op).s[0], expect)
        self.assertEqual(run("8 f STO 3 f 7").s[0], 0xE0)
        self.assertEqual(run("8 f STO 3 f 8").s[0], 7)
        self.assertEqual(run("F F g 7").s[0], 8)
        self.assertEqual(run("0 ENTER 5 f 4").s[0], 32)
        self.assertEqual(run("F ENTER 2 f 5").s[0], 11)
        self.assertEqual(run("F ENTER 2 f 6").msg, "SIM")

    def test_shifts(self):
        self.assertEqual(run("8 f STO 8 1 g B").s[0], 0xC0)
        self.assertEqual(run("8 f STO 8 1 f B").s[0], 0x40)
        self.assertEqual(run("8 f STO 8 1 f C").s[0], 3)
        c = run("8 f STO 8 0 g C")
        self.assertEqual(c.s[0], 0)
        self.assertTrue(c.flags[4])
        self.assertEqual(run("g D", c).s[0], 128)
        self.assertEqual(run("8 f STO 1 ENTER 3 f F").s[0], 32)
        self.assertEqual(run("8 f STO 3 g A").s[:2], [6, 192])

    def test_double(self):
        c = run("8 f STO f 3 F F ENTER F F g *")
        self.assertEqual(c.s[:2], [254, 1])
        self.assertEqual(run("F F g /", c).s[0], 255)
        c = run("0 f STO f 3 0 f - ENTER g *")
        self.assertEqual(c.s[:2], [(1 << 64) - 2, 1])
        self.assertEqual(run("0 f - g /", c).s[0], (1 << 64) - 1)

    def test_display_flags(self):
        self.assertEqual(run("8 f STO g 4 3 1").display(), "1")
        self.assertEqual(run("8 f STO 1 g 4 3").display(), "01")
        self.assertEqual(run("0 f STO 0 f - BIN f ENTER 7").window, 56)
        self.assertEqual(run("A f DEC").display(), "10")

    def test_memory(self):
        self.assertEqual(run("F STO A 1 RCL A +").s[0], 16)
        self.assertEqual(run("3 STO SST A STO R/S RCL 3").s[0], 10)

    def test_program(self):
        c = run("g R/S ENTER * g R/S 7 R/S")
        self.assertEqual(c.s[0], 49)
        self.assertEqual(run("g R/S f RDN g R/S", c).program, [])

    def test_call_and_return(self):
        c = run("g R/S GSB A 1 + R/S g GTO A ENTER * g GSB g R/S 5 R/S")
        self.assertEqual(c.s[0], 26)
        self.assertEqual(c.calls, [])

    def test_skip(self):
        c = run("g R/S g + CHS 1 + g R/S 5 R/S")
        self.assertEqual(c.s[0], 6)

    def test_interrupt(self):
        c = run("g R/S g GTO A GTO A g R/S")
        c.press("R/S")
        for _ in range(100):
            c.tick()
        self.assertTrue(c.running)
        c.press("R/S")
        self.assertFalse(c.running)

    def test_float(self):
        self.assertEqual(run("f RCL 4 2 g OCT").display(), "1.4142")
        self.assertEqual(run("f RCL 1 1 . 5 f CHS 2 ENTER 2 /").display(), "75.0")
        self.assertEqual(run("f RCL 3 2 g BIN").display(), "0.500")

    def test_sqrt(self):
        self.assertEqual(root(2**64 - 1), 2**32 - 1)
        self.assertEqual(root(0), 0)


if __name__ == "__main__":
    unittest.main()
