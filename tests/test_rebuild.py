import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from examples.sum import SAMPLE, run_sum
from examples.sum.build import OUTPUT, SOURCE, build
from neuraljvm.jdk import jdk_bin
from neuraljvm.specialized import Weights


class RebuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            jdk_bin()
        except FileNotFoundError as error:
            raise unittest.SkipTest(str(error)) from error
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    def test_rebuild_matches_shipped_arrays(self):
        with TemporaryDirectory(dir=OUTPUT.parent) as folder:
            candidate = Path(folder) / "sum.npz"
            build(SOURCE, candidate)
            actual = Weights.load(candidate)
        for name, expected in Weights.load(SAMPLE)._asdict().items():
            with self.subTest(name=name):
                np.testing.assert_array_equal(getattr(actual, name), expected, strict=True)

    def test_change_decrement(self):
        with TemporaryDirectory(dir=OUTPUT.parent) as folder:
            source = Path(folder) / "Sum.java"
            source.write_text(SOURCE.read_text().replace("n--;", "n -= 2;"))
            candidate = Path(folder) / "sum.npz"
            build(source, candidate)
            alternate = Weights.load(candidate)

        original = Weights.load(SAMPLE)
        differences = {
            name: int(np.count_nonzero(getattr(alternate, name) != array))
            for name, array in original._asdict().items()
        }
        self.assertEqual({k: v for k, v in differences.items() if v}, {"up": 1})
        self.assertEqual(run_sum(original, 10), (55, 86))
        self.assertEqual(run_sum(alternate, 10), (30, 46))
