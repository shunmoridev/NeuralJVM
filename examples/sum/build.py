import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from neuraljvm.bytecode import parse_method
from neuraljvm.compiler import bake
from neuraljvm.weights import Weights

from . import run_sum


SOURCE = Path(__file__).with_name("Sum.java")
OUTPUT = Path(__file__).resolve().parents[2] / "build" / "sum.npz"
SAMPLES = (-512, -1, *range(33), 50, 99, 100, 255, 500)


def jdk_bin() -> Path:
    if home := os.environ.get("JAVA_HOME"):
        return Path(home) / "bin"
    if javac := shutil.which("javac"):
        return Path(javac).resolve().parent
    local_bin = Path.home() / ".jdks" / "openjdk-19" / "bin"
    if os.name == "nt" and (local_bin / "javac.exe").is_file():
        return local_bin
    raise FileNotFoundError("Set JAVA_HOME or add the JDK bin directory to PATH")


def build(source: Path, output: Path) -> None:
    jdk = jdk_bin()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        subprocess.run([jdk / "javac", "-g:none", "-d", directory, source], check=True)
        listing = subprocess.check_output(
            [jdk / "javap", "-c", "-classpath", directory, "Sum"], text=True
        )
        code = parse_method(listing, "public static int sum(int);")
        candidate = Path(directory) / "sum.npz"
        bake(code).save(candidate)
        model = Weights.load(candidate)
        reference = subprocess.check_output(
            [jdk / "java", "-cp", directory, "Sum", *map(str, SAMPLES)],
            text=True, timeout=10,
        )
        for n, expected in zip(SAMPLES, reference.splitlines(), strict=True):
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
