"""Launch a compiled Java class with the fixed NeuralJVM decoder."""

import argparse
import locale
import os
import sys
from pathlib import Path

from .classfile import class_file_path, load_main
from .fixed import execute, make_decoder


def _println(text):
    stream = sys.stdout
    if stream.isatty() or not hasattr(stream, "buffer"):
        print(text, file=stream)
        return
    # JDK 25 uses the native stdout encoding for pipes. Only println's terminator
    # gets the platform line separator, not newlines inside the Java string.
    encoding = locale.getencoding() if hasattr(locale, "getencoding") else locale.getpreferredencoding(False)
    stream.buffer.write((text + os.linesep).encode(encoding, errors="replace"))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "build":
        from .build import main as build

        return build(argv[1:])
    parser = argparse.ArgumentParser(prog="neuraljvm", description=__doc__,
                                     epilog="Build Java sources with neuraljvm build --help")
    parser.add_argument("-cp", "-classpath", "--class-path", type=Path, default=Path("."),
                        metavar="DIR", help="one class directory (default: current directory)")
    parser.add_argument("class_name", metavar="CLASS", help="binary class name, e.g. HelloWorld")
    args = parser.parse_args(argv)
    try:
        path = class_file_path(args.class_path, args.class_name)
    except ValueError as error:
        parser.error(str(error))
    try:
        program = load_main(path, args.class_name)
        arguments = ([],) if program.parameters else ()
        execute(make_decoder(), program, *arguments, output=_println)
    except (OSError, ValueError, IndexError, RuntimeError) as error:
        print(f"neuraljvm: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
