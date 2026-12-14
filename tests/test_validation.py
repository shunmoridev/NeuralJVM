import unittest

from neuraljvm.bytecode import Instruction
from neuraljvm.specialized import bake


class ValidationTests(unittest.TestCase):
    def test_invalid_specialized_programs(self):
        push = ("iload_0", ())
        ret = ("ireturn", ())
        for reason, rows in [
            ("branch target", [("goto", (2,)), ret]),
            ("Uninitialized", [("iload_1", ()), ret]),
            ("underflow", [push, ("iadd", ()), ret]),
            ("stack depth", [push, push, push, ret]),
            ("stack depth", [push, ("iinc", (0, 1)), ret]),
            ("stack depth", [push, ("goto", (2,)), ret]),
            ("Missing next", [push]),
            ("iinc", [("iinc", (1, -1)), ret]),
        ]:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, reason):
                bake([Instruction(i, op, args) for i, (op, args) in enumerate(rows)])
