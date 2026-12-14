"""Link verified bytecode into input tokens for the fixed decoder."""

from dataclasses import dataclass, field
import re

import numpy as np

from .bytecode import Instruction
from .fixed.layout import LOCALS, MAX_CODE, OPS, STACK, Program, keys


ARGUMENTS = "[Ljava/lang/String;"
STRING = "Ljava/lang/String;"
STDOUT = "Ljava/io/PrintStream;"
# JLS SE 25 §12.1.4 prefers main(String[]) to main(), regardless of declaration order.
MAIN_PARAMETERS = {f"({ARGUMENTS})V": (ARGUMENTS,), "()V": ()}


@dataclass(frozen=True)
class Method:
    code: list[Instruction]
    descriptor: str = "(I)I"
    calls: dict[int, str] = field(default_factory=dict)
    max_stack: int = STACK
    max_locals: int = LOCALS
    literals: dict[int, str] = field(default_factory=dict)

    def signature(self):
        # JVMS SE 25 §§4.3.2–4.3.3 define descriptors. Outside main we accept only I and [I.
        if self.descriptor in MAIN_PARAMETERS:
            params, result = MAIN_PARAMETERS[self.descriptor], "V"
        else:
            match = re.fullmatch(r"\(((?:\[?I)*)\)(\[?I)", self.descriptor)
            if not match:
                raise ValueError(f"Unsupported descriptor: {self.descriptor}")
            params = tuple(re.findall(r"\[?I", match[1]))
            result = match[2]
        if len(params) > min(self.max_locals, LOCALS):
            raise ValueError("Too many arguments")
        return params, result


def _normalize(row, method, positions, starts):
    offset, op, args = row
    if method.descriptor in MAIN_PARAMETERS:
        if op == "getstatic":
            return "const", -1
        if op in ("ldc", "ldc_w") and args[0] in method.literals:
            return "const", args[0]
        if op == "invokevirtual":
            return "println", 0
        if op == "return":
            return "return", 0
    if op in ("goto", "invokestatic") or op.startswith("if"):
        if op not in OPS or len(args) != 1:
            raise ValueError(f"Unsupported control flow at {offset}: {op}")
        if op == "invokestatic":
            target = method.calls.get(args[0])
            if target not in starts:
                raise ValueError(f"Unresolved static call at {offset}")
            return op, starts[target]
        if args[0] not in positions:
            raise ValueError(f"Invalid branch target at {offset}: {args}")
        return op, positions[args[0]]
    if not args and re.fullmatch(r"iconst_(m1|[0-5])", op):
        return "const", -1 if op == "iconst_m1" else int(op[-1])
    if op in ("bipush", "sipush") and len(args) == 1:
        limit = 128 if op == "bipush" else 32768
        if -limit <= args[0] < limit:
            return "const", args[0]
    if op == "iinc" and len(args) == 2 and 0 <= args[0] < min(method.max_locals, LOCALS):
        if -128 <= args[1] <= 127:
            return f"inc_{args[0]}", args[1]
    if not args and re.fullmatch(r"[ia](load|store)_[0-3]", op):
        if int(op[-1]) < min(method.max_locals, LOCALS):
            return op[1:], 0
    if not args and op in ("iadd", "isub", "iaload", "iastore", "arraylength", "ireturn", "areturn"):
        return op, 0
    raise ValueError(f"Unsupported bytecode at {offset}: {op} {args}")


def _check(method, tokens, start):
    params, result = method.signature()
    # JVMS SE 25 §§2.6.1–2.6.2 place static arguments in locals starting at 0 with an empty stack.
    pending = [(start, (), params + (None,) * (LOCALS - len(params)))]
    seen = {}
    while pending:
        pc, stack, locals_ = pending.pop()
        if pc >= start + len(tokens):
            raise ValueError("Missing next instruction")
        if pc in seen:
            old_stack, old_locals = seen[pc]
            if old_stack != stack:
                raise ValueError(f"Inconsistent stack at instruction {pc}")
            # Only locals initialized with the same type on every incoming path may be read.
            locals_ = tuple(a if a == b else None for a, b in zip(old_locals, locals_, strict=True))
            if locals_ == old_locals:
                continue
        seen[pc] = stack, locals_
        op, arg = tokens[pc - start]
        source = method.code[pc - start]
        consume, produce = (), ()
        if op.startswith(("load_", "store_", "inc_")):
            slot = int(op[-1])
            kind = "I"
            if source.op.startswith("a"):
                kind = locals_[slot]
                if op.startswith("store_"):
                    kind = stack[-1] if stack else None
                if kind not in ("[I", ARGUMENTS, STRING, STDOUT):
                    raise ValueError(f"Invalid reference at {source.offset}")
            if op.startswith("store_"):
                consume = (kind,)
                locals_ = locals_[:slot] + (kind,) + locals_[slot + 1:]
            else:
                if locals_[slot] != kind:
                    raise ValueError(f"Invalid local {slot} at {source.offset}")
                if op.startswith("load_"):
                    produce = (kind,)
        elif op == "const":
            if source.op == "getstatic":
                produce = (STDOUT,)
            elif source.op in ("ldc", "ldc_w"):
                produce = (STRING,)
            else:
                produce = ("I",)
        elif op == "println":
            consume = (STDOUT, STRING)
        elif op == "return":
            if stack or result != "V":
                raise ValueError(f"Invalid void return at {source.offset}")
            continue
        elif op in ("iadd", "isub"):
            consume, produce = ("I", "I"), ("I",)
        elif op == "invokestatic":
            consume, produce = ("I",), ("I",)
        elif op.startswith("if"):
            consume = ("I",) * (2 if op.startswith("if_icmp") else 1)
        elif op == "iaload":
            consume, produce = ("[I", "I"), ("I",)
        elif op == "iastore":
            consume = ("[I", "I", "I")
        elif op == "arraylength":
            consume = (ARGUMENTS,) if stack and stack[-1] == ARGUMENTS else ("[I",)
            produce = ("I",)
        elif op in ("ireturn", "areturn"):
            if stack != (result,) or op != ("ireturn" if result == "I" else "areturn"):
                raise ValueError(f"Invalid return at {source.offset}")
            continue
        elif op != "goto":
            raise ValueError(f"Unknown operation {op}")
        if consume and stack[-len(consume):] != consume:
            raise ValueError(f"Invalid stack at {source.offset}")
        stack = stack[:len(stack) - len(consume)] + produce
        if len(stack) > min(method.max_stack, STACK):
            raise ValueError(f"Stack limit exceeded at {source.offset}")
        if op == "goto" or op.startswith("if"):
            pending.append((arg, stack, locals_))
        if op != "goto":
            pending.append((pc + 1, stack, locals_))
    if len(seen) != len(tokens):
        raise ValueError("Unreachable instructions")


def link(methods: dict[str, Method], entry: str) -> Program:
    """Encode a closed collection of static methods. Calls accept and return one int."""
    if entry not in methods:
        raise ValueError(f"Missing entry method: {entry}")
    order = [entry] + [name for name in methods if name != entry]
    starts = {}
    total = 0
    for name in order:
        method = methods[name]
        if name != "main" and method.descriptor in MAIN_PARAMETERS:
            raise ValueError(f"Unsupported descriptor: {method.descriptor}")
        if not method.code or method.code[0].offset != 0:
            raise ValueError(f"Missing first instruction in {name}")
        starts[name] = total
        total += len(method.code)
    if total > MAX_CODE:
        raise ValueError(f"Program exceeds {MAX_CODE} instructions")
    values = np.zeros((total, len(OPS) + 1))
    for name in order:
        method = methods[name]
        start = starts[name]
        positions = {row.offset: start + i for i, row in enumerate(method.code)}
        if len(positions) != len(method.code) or sorted(positions) != list(positions):
            raise ValueError("Instruction offsets must increase")
        for target in method.calls.values():
            if target not in methods or methods[target].descriptor != "(I)I":
                raise ValueError(f"Unsupported call target {target}")
        tokens = [_normalize(row, method, positions, starts) for row in method.code]
        _check(method, tokens, start)
        for i, (op, arg) in enumerate(tokens, start):
            values[i, OPS.index(op)] = 1
            values[i, -1] = arg
    return Program(keys(np.arange(total)), values, *methods[entry].signature(),
                   methods[entry].literals)
