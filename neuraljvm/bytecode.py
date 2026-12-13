import re
from typing import NamedTuple


class Instruction(NamedTuple):
    offset: int
    op: str
    args: tuple[int, ...]


def parse_method(listing: str, signature: str) -> list[Instruction]:
    """Extract a single method from javap -c output. Branch targets are byte offsets."""
    lines = iter(listing.splitlines())
    if not any(line.strip() == signature for line in lines):
        raise ValueError(f"Method not found: {signature}")
    if next(lines, "").strip() != "Code:":
        raise ValueError(f"Missing Code section for {signature}")

    code = []
    for line in lines:
        if not line.strip() or line.strip() == "}":
            break
        match = re.fullmatch(r"\s*(\d+):\s+(\w+)\s*(.*)", line)
        if not match:
            raise ValueError(f"Unexpected javap line: {line.strip()}")
        offset, op, operands = match.groups()
        if op == "invokestatic":
            operands = operands.partition("//")[0].strip().removeprefix("#")
        try:
            args = tuple(int(x) for x in operands.split(",")) if operands else ()
        except ValueError:
            raise ValueError(f"Unsupported instruction: {line.strip()}") from None
        code.append(Instruction(int(offset), op, args))
    if not code:
        raise ValueError(f"Empty method: {signature}")
    return code
