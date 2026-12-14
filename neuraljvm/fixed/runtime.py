import numpy as np

from .decoder import Decoder
from .layout import (
    ARRAY, AUX, DEFAULT_BUDGET, DEPTH, FAULT, INDEX, INPUT, LOCAL, MAX_ARRAY, MAX_DEPTH,
    ONE, PC, PRINT, READ, STOP, TOP, WIDTH, WRITE, Program, keys,
)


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
