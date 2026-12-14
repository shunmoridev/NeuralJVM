from typing import NamedTuple

import numpy as np

from .layout import (
    ARRAY, AUX, DEPTH, FAULT, HALT, INDEX, INPUT, LOCAL, LOCALS, ONE, OPS, PC, PRINT, READ,
    STACK, STOP, TAKE, TOP, WIDTH, WRAP, WRITE,
)


class Block(NamedTuple):
    gate: np.ndarray
    up: np.ndarray
    down: np.ndarray

    def __call__(self, x):
        return (np.maximum(x @ self.gate, 0) * (x @ self.up)) @ self.down


class Decoder(NamedTuple):
    control: Block
    update: Block

    def save(self, path):
        np.savez(path, **{f"{layer}_{key}": matrix for layer, block in self._asdict().items()
                         for key, matrix in block._asdict().items()})

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            return cls(*(Block(*(data[f"{name}_{key}"] for key in Block._fields))
                         for name in cls._fields))


class _Layer:
    def __init__(self, width):
        self.outputs = np.eye(width)
        self.units = []

    def emit(self, slot, gate, value):
        self.units.append((gate, value, self.outputs[slot]))

    def positive(self, slot, x, coefficient):
        # ReLU(x) - ReLU(x-1) is a strict comparison on integer activations.
        self.emit(slot, x, coefficient)
        shifted = x.copy()
        shifted[ONE] -= 1
        self.emit(slot, shifted, -coefficient)

    def build(self):
        gate, up, down = map(np.stack, zip(*self.units))
        return Block(gate.T.copy(), up.T.copy(), down)


def _inputs(width):
    basis = np.eye(width)
    op = dict(zip(OPS, basis[WIDTH:INPUT - 1], strict=True))
    return basis, op, basis[INPUT - 1]


def _control():
    x, op, arg = _inputs(INPUT)
    one, depth = x[ONE], x[DEPTH]
    a, b, c = x[TOP:TOP + 3]
    layer = _Layer(AUX)
    emit = layer.emit
    emit(TAKE, one, op["goto"] + op["invokestatic"])
    for prefix, delta in (("", a), ("_icmp", b - a)):
        eq, ne, lt, le, gt, ge = (op[f"if{prefix}{suffix}"]
                                  for suffix in ("eq", "ne", "lt", "le", "gt", "ge"))
        emit(TAKE, one, eq + le + ge)
        layer.positive(TAKE, delta, gt + ne - eq - le)
        layer.positive(TAKE, -delta, lt + ne - eq - ge)

    # Keep the carry as a unit flag until the next layer to avoid cancellation near 2**32.
    operations = [(op["iadd"], a + b), (op["isub"], b - a)]
    operations += [(op[f"inc_{i}"], x[LOCAL + i] + arg) for i in range(LOCALS)]
    for active, raw in operations:
        layer.positive(WRAP, raw - (2**31 - 1) * one, -active)
        layer.positive(WRAP, -(2**31) * one - raw, active)

    emit(HALT, one - depth, op["ireturn"] + op["areturn"] + op["return"])
    # JVMS SE 25 §4.1 numbers constant-pool entries from 1, leaving 0 for steps without output.
    emit(PRINT, op["println"], a)
    emit(WRITE, op["invokestatic"], depth + one)
    emit(READ, op["ireturn"], depth)
    emit(ARRAY, op["arraylength"], a)
    emit(ARRAY, op["iaload"], b)
    emit(ARRAY, op["iastore"], c)
    emit(INDEX, op["iaload"], a)
    emit(INDEX, op["iastore"], b)
    emit(READ, op["iaload"], b + a + one)
    emit(WRITE, op["iastore"], c + b + one)
    return layer.build()


def _update():
    x, op, arg = _inputs(INPUT + AUX + WIDTH + 1)
    one, pc, depth = x[ONE], x[PC], x[DEPTH]
    stack = x[TOP:LOCAL]
    a, b = stack[:2]
    take, wrap, halt, _, _, _, index, _ = x[INPUT:INPUT + AUX]
    saved = x[INPUT + AUX:-1]
    length = x[-1]
    layer = _Layer(WIDTH)
    emit = layer.emit
    call = op["invokestatic"]
    returning = op["ireturn"] + op["areturn"] + op["return"]
    resume = returning - halt
    emit(ONE, one, one)
    emit(STOP, one, halt)
    emit(DEPTH, one, depth + call - resume)
    emit(PC, one, pc + one)
    emit(PC, take, arg - pc - one)
    emit(PC, resume, saved[PC] - pc)

    push = op["const"] + sum(op[f"load_{i}"] for i in range(LOCALS))
    pop = sum(op[f"store_{i}"] for i in range(LOCALS))
    pop += sum(flag for name, flag in op.items() if name.startswith("if") and "_icmp" not in name)
    pair = op["println"] + sum(flag for name, flag in op.items() if name.startswith("if_icmp"))
    binary = op["iadd"] + op["isub"] + op["iaload"]
    store = op["iastore"]
    same = one - push - pop - pair - binary - store - call - resume
    for i in range(STACK):
        slot = TOP + i
        if i:
            emit(slot, push, stack[i - 1])
            emit(slot, resume, saved[slot])
        else:
            emit(slot, resume, a)
        emit(slot, same, stack[i])
        if i + 1 < STACK:
            emit(slot, pop + (binary if i else 0), stack[i + 1])
        if i + 2 < STACK:
            emit(slot, pair, stack[i + 2])
        if i + 3 < STACK:
            emit(slot, store, stack[i + 3])
    emit(TOP, op["const"], arg)
    # JVMS SE 25 §6.5 (iadd, isub) keeps the low 32 bits. For isub the top operand is subtracted.
    emit(TOP, op["iadd"], a + b + 2**32 * wrap)
    emit(TOP, op["isub"], b - a + 2**32 * wrap)
    emit(TOP, op["iaload"], saved[TOP])
    emit(TOP, op["arraylength"], length - a)
    emit(FAULT, -index, store + op["iaload"])
    emit(FAULT, index + one - length, store + op["iaload"])

    # On a call the argument becomes local 0. The saved stack still holds the old argument.
    emit(LOCAL, call, a)
    for i in range(LOCALS):
        slot = LOCAL + i
        load, save, inc = (op[f"{kind}_{i}"] for kind in ("load", "store", "inc"))
        emit(TOP, load, x[slot])
        emit(slot, one - call - resume - save, x[slot])
        emit(slot, save, a)
        # JVMS SE 25 §6.5 (iinc) updates a local without consuming an operand stack slot.
        emit(slot, inc, arg + 2**32 * wrap)
        emit(slot, resume, saved[slot])
    return layer.build()


def make_decoder() -> Decoder:
    return Decoder(_control(), _update())
