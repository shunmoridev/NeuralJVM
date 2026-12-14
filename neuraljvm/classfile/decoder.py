from ..bytecode import Instruction
from ..fixed.layout import MAX_CODE
from . import opcodes
from .binary import _Reader


def decode(data):
    reader = _Reader(data)
    code = []
    while reader.pos < len(reader.data):
        offset = reader.pos
        opcode = reader.number(1)
        # JVMS SE 25 §4.9.1 forbids jsr, ret and jsr_w from class version 51.0 onward.
        if opcode in (0xa8, 0xa9, 0xc9) or opcode in opcodes.RESERVED:
            raise ValueError(f"Forbidden opcode 0x{opcode:02x} at byte {offset}")
        if opcode in opcodes.PLAIN:
            op, args = opcodes.PLAIN[opcode], ()
        elif opcode in opcodes.U1:
            op, args = opcodes.U1[opcode], (reader.number(1),)
        elif opcode in opcodes.U2:
            op, args = opcodes.U2[opcode], (reader.number(2),)
        elif opcode in opcodes.SIGNED:
            op, size = opcodes.SIGNED[opcode]
            args = (reader.number(size, signed=True),)
        elif opcode in opcodes.BRANCH or opcode in opcodes.BRANCH_WIDE:
            # JVMS SE 25 §6.5 measures branch offsets from the opcode itself.
            wide = opcode in opcodes.BRANCH_WIDE
            op = (opcodes.BRANCH_WIDE if wide else opcodes.BRANCH)[opcode]
            args = (offset + reader.number(4 if wide else 2, signed=True),)
        elif opcode == 0x84:
            op = opcodes.SPECIAL[opcode]
            args = (reader.number(1), reader.number(1, signed=True))
        elif opcode in opcodes.SPECIAL:
            raise ValueError(f"Unsupported operand format for {opcodes.SPECIAL[opcode]} at byte {offset}")
        else:
            raise ValueError(f"Unsupported opcode 0x{opcode:02x} at byte {offset}")
        code.append(Instruction(offset, op, args))
        if len(code) > MAX_CODE:
            raise ValueError("Method exceeds instruction limit")
    return code
