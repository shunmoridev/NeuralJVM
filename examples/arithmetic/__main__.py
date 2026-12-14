import argparse

from neuraljvm.fixed import TOP, execute, make_decoder
from neuraljvm.program import Method, link

from . import read_code


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run two integers through the fixed NeuralJVM decoder.")
    parser.add_argument("values", nargs="*", type=int, metavar="N", help="two integers (default: 3 5)")
    parser.add_argument("--op", choices=("add", "subtract", "max"), default="add")
    parser.add_argument("--trace", action="store_true", help="show each bytecode and the top stack slot")
    args = parser.parse_args(argv)
    if len(args.values) not in (0, 2):
        parser.error("Pass two integers, e.g. 3 5. For the loop demo, use pixi run sum.")
    a, b = args.values or (3, 5)
    try:
        code = read_code(args.op)
        program = link({args.op: Method(code, "(II)I")}, args.op)

        def trace(step, row, state, nxt):
            print(f"{step}  pc={row}  {code[row].op:<10} top={int(nxt[TOP])}")

        value, steps = execute(make_decoder(), program, a, b, trace=trace if args.trace else None)
        print(f"{args.op}({a}, {b}) = {value}  ({steps} steps)")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
