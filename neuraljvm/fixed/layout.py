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
