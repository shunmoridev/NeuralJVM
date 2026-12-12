from pathlib import Path

from neuraljvm.runtime import run
from neuraljvm.weights import Weights


SAMPLE = Path(__file__).with_name("sum.npz")


def run_sum(weights: Weights, n: int) -> tuple[int, int]:
    if not -512 <= n <= 500:
        raise ValueError("Demo input range: -512 to 500")
    return run(weights, n)
