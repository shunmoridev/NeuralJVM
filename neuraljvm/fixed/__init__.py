"""A fixed recurrent decoder. Programs supply attention keys and values, never weights."""

from .decoder import Block, Decoder, make_decoder
from .layout import (
    STACK, LOCALS, MAX_CODE, MAX_DEPTH, MAX_ARRAY, DEFAULT_BUDGET, LOCAL, WIDTH, OPS, INPUT,
    ONE, PC, DEPTH, STOP, FAULT, TOP, TAKE, WRAP, HALT, READ, WRITE, ARRAY, INDEX, PRINT,
    AUX, Program, keys,
)
from .runtime import execute
