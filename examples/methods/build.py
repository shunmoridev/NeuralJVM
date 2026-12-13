import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.sum.build import OUTPUT, SOURCE
from neuraljvm.bytecode import parse_method
from neuraljvm.compiler import bake
from neuraljvm.jdk import compile_java, disassemble, reference
from neuraljvm.runtime import run
from neuraljvm.weights import Weights


HERE = Path(__file__).parent
PROGRAMS = {"twice": "Methods", "positive": "Methods", "sum": "Sum"}
INPUTS = range(-512, 501)


def cases(directory):
    compile_java(directory, SOURCE, HERE / "Methods.java", HERE / "Reference.java")
    listings = {name: disassemble(directory, name) for name in set(PROGRAMS.values())}
    rows = reference(directory, "Reference")
    if len(rows) != len(INPUTS):
        raise ValueError("Incomplete Java comparison")
    for column, (name, owner) in enumerate(PROGRAMS.items()):
        code = parse_method(listings[owner], f"public static int {name}(int);")
        yield name, code, [int(row.split()[column]) for row in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=[*PROGRAMS, "all"], default="all", nargs="?")
    args = parser.parse_args()
    output = OUTPUT.parent / "methods"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        for name, code, answers in cases(Path(tmp)):
            if args.method not in ("all", name):
                continue
            candidate = Path(tmp) / f"{name}.npz"
            bake(code).save(candidate)
            weights = Weights.load(candidate)
            for n, expected in zip(INPUTS, answers, strict=True):
                actual, _ = run(weights, n)
                if expected != actual:
                    raise ValueError(f"{name}({n}): {expected=} {actual=}")
            candidate.replace(output / candidate.name)
            print(f"{name}: {len(answers)} Java matches, {len(code)} instructions")


if __name__ == "__main__":
    main()
