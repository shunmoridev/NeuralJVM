import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.sum.build import OUTPUT, SOURCE
from neuraljvm.build import save_specialized
from neuraljvm.bytecode import parse_method
from neuraljvm.jdk import compile_java, disassemble, reference


HERE = Path(__file__).parent
REFERENCE_COLUMNS = {"twice": "Methods", "positive": "Methods", "sum": "Sum"}
INPUTS = range(-512, 501)


def cases(directory):
    compile_java(directory, SOURCE, HERE / "Methods.java", HERE / "Reference.java")
    listings = {name: disassemble(directory, name) for name in set(REFERENCE_COLUMNS.values())}
    rows = reference(directory, "Reference")
    if len(rows) != len(INPUTS):
        raise ValueError("Incomplete Java comparison")
    for column, (name, owner) in enumerate(REFERENCE_COLUMNS.items()):
        code = parse_method(listings[owner], f"public static int {name}(int);")
        yield name, code, [int(row.split()[column]) for row in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=[*REFERENCE_COLUMNS, "all"], default="all", nargs="?")
    args = parser.parse_args()
    output = OUTPUT.parent / "methods"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        for name, code, answers in cases(Path(tmp)):
            if args.method not in ("all", name):
                continue
            save_specialized(code, output / f"{name}.npz", zip(INPUTS, answers, strict=True))
            print(f"{name}: {len(answers)} Java matches, {len(code)} instructions")


if __name__ == "__main__":
    main()
