import argparse
import json
from pathlib import Path

from neuraljvm.classfile import class_file_path, load_program
from neuraljvm.fixed import DEFAULT_BUDGET, DEPTH, LOCAL, OPS, TOP, Decoder, execute

from .build import CLASSES, MODEL


def main():
    parser = argparse.ArgumentParser(description="Run a compiled static method on the fixed decoder.")
    parser.add_argument("method", help="Class.method")
    parser.add_argument("arguments", nargs="*", type=json.loads, help="int or JSON int array")
    parser.add_argument("--classes", type=Path, default=CLASSES)
    parser.add_argument("--weights", type=Path, default=MODEL)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    args = parser.parse_args()
    owner, _, method = args.method.rpartition(".")
    if not owner or not method.replace("$", "_").isidentifier():
        parser.error("Use Class.method")
    try:
        program = load_program(class_file_path(args.classes, owner), method)
        decoder = Decoder.load(args.weights)

        def trace(step, row, state, nxt):
            op = OPS[program.tokens[row, :-1].argmax()]
            print(f"{step:4d} pc={row:3d} {op:12s} depth={int(state[DEPTH])} "
                  f"locals={nxt[LOCAL:].astype(int).tolist()} top={int(nxt[TOP])}")

        value, steps = execute(decoder, program, *args.arguments, budget=args.budget,
                               trace=trace if args.trace else None)
    except FileNotFoundError as error:
        parser.error(f"{error.filename} missing. Prepare the examples with 'pixi run compile'.")
    except (ValueError, OSError, KeyError, RuntimeError, IndexError) as error:
        parser.error(str(error))
    print(f"{args.method} = {value}  ({steps} steps)")


if __name__ == "__main__":
    main()
