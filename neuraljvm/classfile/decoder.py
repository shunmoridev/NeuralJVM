from ..bytecode import Instruction
from ..fixed.layout import MAX_CODE
from .binary import _Reader


_PLAIN = {
    0xb1: "return",
    0x02: "iconst_m1", 0x2e: "iaload", 0x4f: "iastore", 0x60: "iadd", 0x64: "isub",
    0xac: "ireturn", 0xb0: "areturn", 0xbe: "arraylength",
    **{0x03 + i: f"iconst_{i}" for i in range(6)},
    **{base + i: f"{op}_{i}" for base, op in (
        (0x1a, "iload"), (0x2a, "aload"), (0x3b, "istore"), (0x4b, "astore")
    ) for i in range(4)},
}
_CONDITIONS = ("eq", "ne", "lt", "ge", "gt", "le")
_BRANCH = {
    0xa7: "goto",
    **{0x99 + i: "if" + suffix for i, suffix in enumerate(_CONDITIONS)},
    **{0x9f + i: "if_icmp" + suffix for i, suffix in enumerate(_CONDITIONS)},
}


def decode(data):
    reader = _Reader(data)
    code = []
    while reader.pos < len(reader.data):
        offset = reader.pos
        opcode = reader.number(1)
        if opcode in _PLAIN:
            op, args = _PLAIN[opcode], ()
        elif opcode in _BRANCH:
            # JVMS SE 21 §6.5 (goto, if<cond>, if_icmp<cond>) measures signed offsets from the opcode.
            op, args = _BRANCH[opcode], (offset + reader.number(signed=True),)
        elif opcode in (0x10, 0x11):
            op = "bipush" if opcode == 0x10 else "sipush"
            args = (reader.number(opcode - 0x0f, signed=True),)
        elif opcode == 0x84:
            op, args = "iinc", (reader.number(1), reader.number(1, signed=True))
        elif opcode in (0x12, 0x13, 0xb2, 0xb6, 0xb8):
            op = {0x12: "ldc", 0x13: "ldc_w", 0xb2: "getstatic",
                  0xb6: "invokevirtual", 0xb8: "invokestatic"}[opcode]
            args = (reader.number(1 if opcode == 0x12 else 2),)
        else:
            raise ValueError(f"Unsupported opcode 0x{opcode:02x} at byte {offset}")
        code.append(Instruction(offset, op, args))
        if len(code) > MAX_CODE:
            raise ValueError("Method exceeds instruction limit")
    return code
