import unittest

from neuraljvm.bytecode import Instruction, parse_method
from neuraljvm.compiler import bake
from neuraljvm.runtime import run


class CompilerTests(unittest.TestCase):
    def test_method_boundaries_and_byte_offsets(self):
        code = parse_method("""
          public static int select(int);
            Code:
               0: iload_0
               1: ifle          6
               4: iload_0
               5: ireturn
               6: iconst_0
               7: ireturn

          public static void main(java.lang.String[]);
            Code:
               0: return
        """, "public static int select(int);")
        self.assertEqual(len(code), 6)
        self.assertEqual(code[1], Instruction(1, "ifle", (6,)))
        model = bake(code)
        for n in (-4, 0, 1, 4):
            with self.subTest(n=n):
                self.assertEqual(run(model, n), (max(0, n), 4))

    def test_unsupported_opcode(self):
        code = [Instruction(0, "imul", ()), Instruction(1, "ireturn", ())]
        with self.assertRaisesRegex(ValueError, "Unsupported bytecode at 0: imul"):
            bake(code)

    def test_missing_method(self):
        with self.assertRaisesRegex(ValueError, "Method not found"):
            parse_method("public class Sum {}", "public static int sum(int);")
