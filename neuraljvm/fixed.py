"""A fixed recurrent decoder. Programs supply attention keys and values, never weights."""

from typing import NamedTuple

import numpy as np


STACK = 5
LOCALS = 4
MAX_CODE = 256
MAX_DEPTH = 32
MAX_ARRAY = 16
# Reverse-sorting 16 entries in ArrayOps.sort takes 6,368 steps on JDK 21.
DEFAULT_BUDGET = 8192
ONE, PC, DEPTH, STOP, FAULT, TOP = range(6)
LOCAL = TOP + STACK
WIDTH = LOCAL + LOCALS
OPS = (
    "const", "iadd", "isub", "goto", "ireturn", "invokestatic",
    "iaload", "iastore", "arraylength", "areturn",
    *(f"{kind}_{i}" for kind in ("load", "store", "inc") for i in range(LOCALS)),
    *(f"if{prefix}{cond}" for prefix in ("", "_icmp") for cond in ("eq", "ne", "lt", "le", "gt", "ge")),
    "println", "return",
)
INPUT = WIDTH + len(OPS) + 1
TAKE, WRAP, HALT, READ, WRITE, ARRAY, INDEX, PRINT, AUX = range(9)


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
    # JVMS SE 21 §4.1 numbers constant-pool entries from 1, leaving 0 for steps without output.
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
    # JVMS SE 21 §6.5 (iadd, isub) keeps the low 32 bits. For isub the top operand is subtracted.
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
        # JVMS SE 21 §6.5 (iinc) updates a local without consuming an operand stack slot.
        emit(slot, inc, arg + 2**32 * wrap)
        emit(slot, resume, saved[slot])
    return layer.build()


def make_decoder() -> Decoder:
    return Decoder(_control(), _update())


def keys(addresses):
    # The dot product with [query, 1] is query**2 - (address - query)**2.
    addresses = np.asarray(addresses, dtype=np.float64)
    return np.stack((2 * addresses, -addresses**2), axis=-1)


class Program(NamedTuple):
    keys: np.ndarray
    tokens: np.ndarray
    parameters: tuple[str, ...]
    result: str
    literals: dict[int, str] | None = None


def _read(memory, values, address):
    scores = memory[:, 0] * address + memory[:, 1]
    return values[len(scores) - 1 - np.argmax(scores[::-1])]


def execute(model: Decoder, program: Program, *args, budget=DEFAULT_BUDGET, trace=None, output=None):
    """Run one invocation. Array inputs are copied and returned by value."""
    if len(args) != len(program.parameters):
        raise ValueError("Wrong number of arguments")
    if not 1 <= budget <= 65536:
        raise ValueError("Step budget must be in 1..65536")
    state = np.zeros(WIDTH)
    state[ONE] = 1
    initial = [(0, 0)]
    for i, (kind, arg) in enumerate(zip(program.parameters, args, strict=True)):
        if kind == "I":
            state[LOCAL + i] = _int32(arg)
        else:
            if not isinstance(arg, (list, tuple)) or len(arg) > MAX_ARRAY:
                raise ValueError(f"Expected int array of length 0..{MAX_ARRAY}")
            base = MAX_DEPTH + 1 + i * (MAX_ARRAY + 1)
            state[LOCAL + i] = base
            initial.append((base, len(arg)))
            initial.extend((base + j + 1, _int32(v)) for j, v in enumerate(arg))

    size = len(initial)
    memory = np.empty((size + budget, 2))
    values = np.empty((size + budget, WIDTH))
    memory[:size] = keys([k for k, _ in initial])
    values[:size] = 0
    values[:size, TOP] = [v for _, v in initial]
    tokens = program.tokens
    inputs = model.control.gate.shape[0]
    aux = model.control.down.shape[1]
    # Pre-console archives have two fewer opcode columns and no output channel.
    if (inputs, aux) == (INPUT - 2, AUX - 1):
        if program.result == "V":
            raise ValueError("Rebuild the decoder with 'pixi run compile' for main support")
        tokens = np.delete(tokens, [-3, -2], axis=1)
    elif (inputs, aux) != (INPUT, AUX):
        raise ValueError("Unsupported decoder layout")
    if program.result == "V" and output is None:
        raise ValueError("Run main with the neuraljvm command")
    features = np.empty(inputs + aux + WIDTH + 1)
    for step in range(1, budget + 1):
        row = np.argmax(program.keys @ state[[PC, ONE]])
        features[:WIDTH] = state
        features[WIDTH:inputs] = tokens[row]
        control = model.control(features[:inputs])
        features[inputs:inputs + aux] = control
        history = memory[:size], values[:size]
        features[inputs + aux:-1] = _read(*history, control[READ])
        features[-1] = _read(*history, control[ARRAY])[TOP]
        nxt = model.update(features)
        if trace is not None:
            trace(step, int(row), state.copy(), nxt.copy())
        if nxt[FAULT]:
            raise IndexError(f"Array index {int(control[INDEX])} outside length {int(features[-1])}")
        if nxt[DEPTH] > MAX_DEPTH:
            raise RuntimeError(f"Call depth exceeds {MAX_DEPTH}")
        if output is not None and aux > PRINT and control[PRINT]:
            output(program.literals[int(control[PRINT])])
        if nxt[STOP]:
            if program.result == "V":
                return None, step
            result = int(nxt[TOP])
            if program.result == "[I":
                length = int(_read(*history, result)[TOP])
                return [int(_read(*history, result + j + 1)[TOP]) for j in range(length)], step
            return result, step
        addr = control[WRITE]
        memory[size] = (2 * addr, -addr * addr)
        values[size] = state
        size += 1
        state = nxt
    raise RuntimeError(f"No halt in {budget} steps")


def _int32(n):
    # JVMS SE 21 §2.3.1 defines int as a signed 32-bit two's-complement value.
    if type(n) is not int or not -(2**31) <= n < 2**31:
        raise ValueError("Expected signed 32-bit integer")
    return n
