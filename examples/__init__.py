"""Runnable examples shipped with NeuralJVM."""

from neuraljvm.runtime import run
from neuraljvm.weights import Weights


def run_sample(weights: Weights, n: int) -> tuple[int, int]:
    if not -512 <= n <= 500:
        raise ValueError("Demo input range: -512 to 500")
    return run(weights, n)
