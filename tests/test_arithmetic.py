import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from examples.arithmetic.__main__ import main


class ArithmeticTests(unittest.TestCase):
    def demo(self, *args):
        output = StringIO()
        with redirect_stdout(output), patch("subprocess.Popen", side_effect=AssertionError("No JDK")):
            main(list(args))
        return output.getvalue().splitlines()

    def test_first_run(self):
        self.assertEqual(self.demo(), ["add(3, 5) = 8  (4 steps)"])
        lines = self.demo("3", "5", "--trace")
        self.assertEqual([line.split()[2:] for line in lines[:-1]], [
            ["iload_0", "top=3"], ["iload_1", "top=5"],
            ["iadd", "top=8"], ["ireturn", "top=8"],
        ])
        self.assertEqual(lines[-1], self.demo()[0])

    def test_operand_order_and_overflow(self):
        for a, b, expected in [(8, 3, 5), (3, 8, -5), (-2, -5, 3)]:
            self.assertEqual(self.demo("--op", "subtract", str(a), str(b)),
                             [f"subtract({a}, {b}) = {expected}  (4 steps)"])
        self.assertEqual(self.demo("2147483647", "1"), ["add(2147483647, 1) = -2147483648  (4 steps)"])

    def test_both_branch_paths_and_equality(self):
        for a, b, next_pc in [(3, 5, 5), (5, 3, 3), (5, 5, 5)]:
            lines = self.demo("--op", "max", str(a), str(b), "--trace")
            self.assertIn("if_icmple", lines[2])
            self.assertIn(f"pc={next_pc}", lines[3])
            self.assertEqual(lines[-1], f"max({a}, {b}) = 5  (5 steps)")

    def test_invalid_arguments(self):
        for values in [("3",), ("1", "2", "3"), ("2147483648", "0"), ("0", "-2147483649")]:
            with self.subTest(values=values), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                self.demo(*values)
            self.assertEqual(error.exception.code, 2)
