import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from neuraljvm.build import main as build_cli, save_specialized
from neuraljvm.bytecode import parse_method
from neuraljvm.jdk import compile_java, disassemble, reference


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
        answers = reference(directory, "Sum", *SAMPLES)
        save_specialized(code, output, zip(SAMPLES, map(int, answers), strict=True))
    print(f"{len(code)} instructions, {len({row.op for row in code})} opcodes")
    print(f"Matched Java on {len(SAMPLES)} inputs")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(build_cli(sys.argv[1:]))
    try:
        build(SOURCE, OUTPUT)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from error
    print("Saved build/sum.npz")
