import argparse
from pathlib import Path

from neuraljvm.specialized import Weights

from . import SAMPLE, run_sum


def main():
    parser = argparse.ArgumentParser(description="Run the NeuralJVM sum example.")
    parser.add_argument("--weights", type=Path, default=SAMPLE)
    parser.add_argument("n", type=int, nargs="*", default=[0, 3, 10, 100])
    args = parser.parse_args()
    try:
        weights = Weights.load(args.weights)
        for n in args.n:
            answer, steps = run_sum(weights, n)
            print(f"sum({n}) = {answer}  ({steps} steps)")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
