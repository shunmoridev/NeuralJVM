import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from neuraljvm.bytecode import parse_method
from neuraljvm.compiler import bake
from neuraljvm.jdk import compile_java, disassemble, reference
from neuraljvm.weights import Weights

from . import run_sum


SOURCE = Path(__file__).with_name("Sum.java")
OUTPUT = Path(__file__).resolve().parents[2] / "build" / "sum.npz"
SAMPLES = (-512, -1, *range(33), 50, 99, 100, 255, 500)


def build(source: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        directory = Path(directory)
        compile_java(directory, source)
        listing = disassemble(directory, "Sum")
        code = parse_method(listing, "public static int sum(int);")
        candidate = Path(directory) / "sum.npz"
        bake(code).save(candidate)
        model = Weights.load(candidate)
        answers = reference(directory, "Sum", *SAMPLES)
        for n, expected in zip(SAMPLES, answers, strict=True):
            answer, _ = run_sum(model, n)
            if answer != int(expected):
                raise ValueError(f"n={n}: model={answer}, Java={expected}")
        candidate.replace(output)
    print(f"{len(code)} instructions, {len({row.op for row in code})} opcodes")
    print(f"Matched Java on {len(SAMPLES)} inputs")


if __name__ == "__main__":
    try:
        build(SOURCE, OUTPUT)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from error
    print("Saved build/sum.npz")
