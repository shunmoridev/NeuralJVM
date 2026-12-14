import numpy as np

from ..bytecode import Instruction
from .verify import verify_specialized
from .weights import Weights


def bake(code: list[Instruction]) -> Weights:
    """Specialize a method with two integer locals and a two-slot stack.

    Only the specialized subset is accepted. No JVM class verification is performed.
    """
    verify_specialized(code)
    basis = np.eye(8 + len(code))
    one, top, below, write0, write1, payload, read, stop = basis[:8]
    pc = {row.offset: slot for row, slot in zip(code, basis[8:])}
    query = np.zeros((len(basis), 2))
    units = []

    def emit(gate, value, destination):
        units.append((gate, value, destination))

    # The residual carries the constant 1. All other slots describe only one step.
    for slot in basis[1:]:
        emit(one, slot, -slot)

    for i, (offset, op, args) in enumerate(code):
        active = pc[offset]
        if op == "ireturn":
            emit(active, one, stop)
            emit(active, top, top)
            continue
        if op == "goto":
            emit(active, one, pc[args[0]])
            continue
        following = pc[code[i + 1].offset]
        if op == "ifle":
            jump = pc[args[0]]
            emit(active, one, jump)
            # ReLU(x) - ReLU(x-1) is exactly the positive flag for integer x.
            emit(top, active, following - jump)
            emit(top - one, active, jump - following)
            continue
        emit(active, one, following)
        if op in ("iconst_0", "iload_0", "iload_1"):
            emit(active, top, below)
            if op != "iconst_0":
                query[:, int(op[-1])] += active
                emit(active, read, top)
        elif op == "istore_1":
            emit(active, one, write1)
            emit(active, top, payload)
            emit(active, below, top)
        elif op == "iadd":
            # JVMS SE 25 §6.5 (iadd, iinc) requires int wraparound. This specialized model assumes no overflow.
            emit(active, top + below, top)
        elif op == "iinc" and args[0] == 0:
            query[:, 0] += active
            emit(active, one, write0)
            emit(active, read + args[1] * one, payload)

    gate, up, down = (np.stack(items) for items in zip(*units))
    return Weights(
        start=one + write0 + pc[0],
        seed=payload,
        query=query,
        key=np.stack([write0, write1], axis=1),
        value=payload,
        output=read,
        gate=gate.T,
        up=up.T,
        down=down,
        stop=stop,
        result=top,
    )
