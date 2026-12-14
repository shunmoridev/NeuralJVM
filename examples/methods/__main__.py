import argparse
from pathlib import Path

from examples import run_sample
from neuraljvm.specialized import Weights


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("weights", type=Path)
    parser.add_argument("n", type=int, nargs="+")
    args = parser.parse_args()
    weights = Weights.load(args.weights)
    for n in args.n:
        try:
            value, steps = run_sample(weights, n)
        except ValueError as error:
            parser.error(str(error))
        print(f"{args.weights.stem}({n}) = {value}  ({steps} steps)")


if __name__ == "__main__":
    main()
