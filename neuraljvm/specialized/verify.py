from ..bytecode import Instruction


SPECIALIZED = {
    "iconst_0", "iload_0", "iload_1", "istore_1", "iadd", "iinc", "goto", "ifle", "ireturn",
}


def verify_specialized(code: list[Instruction]) -> None:
    """Check the restricted stack and local layout assumed by the specialized model."""
    if not code or code[0].offset != 0:
        raise ValueError("Expected first instruction at offset 0")
    positions = {row.offset: i for i, row in enumerate(code)}
    if len(positions) != len(code) or list(positions) != sorted(positions):
        raise ValueError("Instruction offsets must increase")
    for offset, op, args in code:
        if op not in SPECIALIZED:
            raise ValueError(f"Unsupported bytecode at {offset}: {op} {args}")
        if op in ("goto", "ifle"):
            if len(args) != 1 or args[0] not in positions:
                raise ValueError(f"Invalid branch target at {offset}: {args}")
        elif op == "iinc":
            if len(args) != 2 or args[0] != 0 or not -128 <= args[1] <= 127:
                raise ValueError(f"Unsupported iinc at {offset}: {args}")
        elif args:
            raise ValueError(f"Unexpected operands at {offset}: {args}")

    pending = [(0, 0, False)]
    heights = {}
    seen = set()
    while pending:
        offset, depth, initialized = pending.pop()
        if heights.setdefault(offset, depth) != depth:
            raise ValueError(f"Inconsistent stack at {offset}")
        if (offset, initialized) in seen:
            continue
        seen.add((offset, initialized))
        i = positions[offset]
        _, op, args = code[i]
        if op == "iload_1" and not initialized:
            raise ValueError(f"Uninitialized local 1 at {offset}")
        if op.startswith(("iconst_", "iload_")):
            depth += 1
        elif op in ("istore_1", "iadd", "ifle", "ireturn"):
            if depth < (2 if op == "iadd" else 1):
                raise ValueError(f"Stack underflow at {offset}")
            depth -= 1
        if depth > 2 or (op in ("ifle", "goto", "iinc", "ireturn") and depth):
            raise ValueError(f"Unsupported stack depth at {offset}: {depth}")
        if op in ("ifle", "goto"):
            pending.append((args[0], depth, initialized))
        if op not in ("ireturn", "goto"):
            if i + 1 == len(code):
                raise ValueError(f"Missing next instruction after {offset}")
            pending.append((code[i + 1].offset, depth, initialized or op == "istore_1"))
    if len(heights) != len(code):
        raise ValueError("Unreachable instructions")
