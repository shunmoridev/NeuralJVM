import unittest
from unittest.mock import patch

import numpy as np

from neuraljvm.bytecode import Instruction
from neuraljvm.fixed import MAX_CODE, execute, make_decoder
from neuraljvm.program import Method, link


def program(*ops):
    code = [Instruction(i, op[0], tuple(op[1:])) for i, op in enumerate(ops)]
    return link({"example": Method(code)}, "example")


class DecoderTests(unittest.TestCase):
    def test_same_weights_on_new_programs(self):
        decoder = make_decoder()
        copies = [m.copy() for block in decoder for m in block]
        # These instructions are assembled after constructing the decoder.
        plus = program(("iload_0",), ("bipush", 7), ("iadd",), ("ireturn",))
        difference = program(("iload_0",), ("bipush", 5), ("isub",), ("ireturn",))
        with patch("subprocess.run", side_effect=AssertionError("No Java during inference")):
            for p, n, expected in [(plus, 4, 11), (difference, 4, -1), (plus, -4, 3)]:
                self.assertEqual(execute(decoder, p, n), (expected, 4))
        for a, b in zip(copies, (m for block in decoder for m in block), strict=True):
            np.testing.assert_array_equal(a, b, strict=True)

    def test_branch_after_wrap(self):
        code = program(("iload_0",), ("iconst_1",), ("iadd",), ("iflt", 6),
                       ("iconst_0",), ("ireturn",), ("iconst_1",), ("ireturn",))
        model = make_decoder()
        self.assertEqual(execute(model, code, 2**31 - 1)[0], 1)
        self.assertEqual(execute(model, code, 2**31 - 2)[0], 0)

    def test_limits(self):
        decoder = make_decoder()
        forever = program(("goto", 0))
        with self.assertRaisesRegex(RuntimeError, "No halt in 2"):
            execute(decoder, forever, 0, budget=2)
        for n in (True, 1.1, -(2**31) - 1, 2**31):
            with self.assertRaises(ValueError):
                execute(decoder, forever, n)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            program(*([("goto", 0)] * (MAX_CODE + 1)))
        for bad in [(("goto", 7),), (("iload_1",), ("ireturn",)),
                    (("iadd",),), (("iconst_1",), ("areturn",)),
                    (("iload_0",), ("invokestatic", 8), ("ireturn",))]:
            with self.assertRaises(ValueError):
                program(*bad)

    def test_comparison_signs(self):
        decoder = make_decoder()
        for cond, matches in {"eq": {0}, "ne": {-1, 1}, "lt": {-1}, "ge": {0, 1},
                              "le": {-1, 0}, "gt": {1}}.items():
            for pair in (False, True):
                pushes = [("iload_0",)] + ([("iconst_0",)] if pair else [])
                op = ("if_icmp" if pair else "if") + cond
                p = program(*pushes, (op, len(pushes) + 3), ("iconst_0",),
                            ("ireturn",), ("iconst_1",), ("ireturn",))
                for n in (-1, 0, 1):
                    with self.subTest(op=op, n=n):
                        self.assertEqual(execute(decoder, p, n)[0], int(n in matches))
