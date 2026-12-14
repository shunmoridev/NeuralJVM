"""Compile Java sources and create NeuralJVM weights."""

import argparse
import subprocess
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from .bytecode import Instruction
from .classfile import ClassFile
from .compiler import bake
from .fixed import make_decoder
from .jdk import compile_java
from .runtime import run
from .weights import Weights


def java_sources(paths: Iterable[Path]) -> tuple[Path, ...]:
    sources = set()
    for path in paths:
        if path.is_dir():
            files = [p.resolve() for p in path.rglob("*.java") if p.is_file()]
            if not files:
                raise ValueError(f"No Java sources in {path}")
            sources.update(files)
        elif path.is_file() and path.suffix == ".java":
            sources.add(path.resolve())
        else:
            raise ValueError(f"Expected a Java file or directory: {path}")
    return tuple(sorted(sources))


def _select_method(classes: Path, target: str) -> tuple[str, list[Instruction]]:
    owner, _, name = target.rpartition(".")
    if not name or target.startswith("."):
        raise ValueError("Use --bake method or --bake Class.method")
    matches = []
    for path in sorted(classes.rglob("*.class")):
        class_name = ".".join(path.relative_to(classes).with_suffix("").parts)
        if owner and owner != class_name:
            continue
        cls = ClassFile(path.read_bytes())
        if name in cls.methods:
            matches.append((class_name, cls))
    if not matches:
        raise ValueError(f"No static method {target} in the compiled sources")
    if len(matches) > 1:
        names = ", ".join(f"{owner}.{name}" for owner, _ in matches)
        raise ValueError(f"Ambiguous method {target}. Choose one of {names}")
    class_name, cls = matches[0]
    # JVMS SE 21 §4.3.3 encodes the specialized model's single int argument and int result as (I)I.
    if cls.methods[name][0] != "(I)I":
        raise ValueError(f"Expected static int {name}(int) for --bake")
    return f"{class_name}.{name}", cls.method(name).code


def save_specialized(code: list[Instruction], output: Path,
                     checks: Iterable[tuple[int, int]] = ()) -> None:
    """Publish only after reading the saved weights and passing all supplied checks."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / "weights.npz"
        bake(code).save(candidate)
        weights = Weights.load(candidate)
        for n, expected in checks:
            actual, _ = run(weights, n)
            if actual != expected:
                raise ValueError(f"{output.stem}({n}): model={actual}, Java={expected}")
        candidate.replace(output)


def build(paths: Iterable[Path], output: Path, *, method: str | None = None,
          decoder: bool = False) -> None:
    sources = java_sources(paths)
    if not sources and (method is not None or not decoder):
        raise ValueError("Specify Java sources or use --decoder alone")
    output.mkdir(parents=True, exist_ok=True)
    # Resolve targets only among this compilation's classes, never stale build products.
    with TemporaryDirectory(dir=output) as tmp:
        staging = Path(tmp)
        classes = staging / "classes"
        if sources:
            classes.mkdir()
            compile_java(classes, *sources)
        if method is not None:
            name, code = _select_method(classes, method)
            save_specialized(code, staging / "methods" / f"{name}.npz")
        if decoder:
            make_decoder().save(staging / "decoder.npz")
        for artifact in sorted(staging.rglob("*")):
            if artifact.is_file():
                destination = output / artifact.relative_to(staging)
                destination.parent.mkdir(parents=True, exist_ok=True)
                artifact.replace(destination)
                print(f"Saved {destination}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="neuraljvm build", description=__doc__)
    parser.add_argument("sources", type=Path, nargs="*", help="Java files or directories (recursive)")
    parser.add_argument("-d", "--output", type=Path, default=Path("build"), help="output directory")
    parser.add_argument("--bake", metavar="[CLASS.]METHOD", help="specialize a supported static int method")
    parser.add_argument("--decoder", action="store_true", help="generate the shared decoder")
    args = parser.parse_intermixed_args(argv)
    try:
        build(args.sources, args.output, method=args.bake, decoder=args.decoder)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"neuraljvm build: {error}\n")
    return 0


if __name__ == "__main__":
    main()
