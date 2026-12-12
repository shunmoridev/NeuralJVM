import unittest

from examples.sum import SAMPLE, run_sum
from neuraljvm.runtime import run
from neuraljvm.weights import Weights


class SumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = Weights.load(SAMPLE)

    def test_result_and_step_count(self):
        for n in (-512, -1, 0, 1, 2, 3, 10, 100, 499, 500):
            with self.subTest(n=n):
                positive = max(0, n)
                expected = positive * (positive + 1) // 2
                self.assertEqual(run_sum(self.weights, n), (expected, 8 * positive + 6))

    def test_input_limits(self):
        for n in (-513, 501):
            with self.assertRaises(ValueError):
                run_sum(self.weights, n)

    def test_halt_on_last_allowed_step(self):
        self.assertEqual(run(self.weights, 3, budget=30), (6, 30))
        with self.assertRaisesRegex(RuntimeError, "No halt in 29 steps"):
            run(self.weights, 3, budget=29)
