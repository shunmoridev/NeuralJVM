"""Launch a compiled Java class with the fixed NeuralJVM decoder."""

import argparse
import locale
import os
import sys
from pathlib import Path

from .classfile import load_main
from .fixed import execute, make_decoder


def _println(text):
    stream = sys.stdout
    if stream.isatty() or not hasattr(stream, "buffer"):
        print(text, file=stream)
        return
    # JDK 21 uses the native stdout encoding for pipes. Only println's terminator
    # gets the platform line separator, not newlines inside the Java string.
    encoding = locale.getencoding() if hasattr(locale, "getencoding") else locale.getpreferredencoding(False)
    stream.buffer.write((text + os.linesep).encode(encoding, errors="replace"))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="neuraljvm", description=__doc__)
    parser.add_argument("-cp", "-classpath", "--class-path", type=Path, default=Path("."),
                        metavar="DIR", help="one class directory (default: current directory)")
    parser.add_argument("class_name", metavar="CLASS", help="binary class name, e.g. HelloWorld")
    args = parser.parse_args(argv)
    parts = args.class_name.split(".")
    if args.class_name.endswith(".class") or not all(part.replace("$", "_").isidentifier() for part in parts):
        parser.error("Expected a class name without a path or .class suffix")
    path = args.class_path.joinpath(*parts).with_suffix(".class")
    try:
        program = load_main(path, args.class_name)
        execute(make_decoder(), program, [], output=_println)
    except (OSError, ValueError, IndexError, RuntimeError) as error:
        print(f"neuraljvm: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
