"""Reader for a bounded subset of Java 21 class files (JVMS §§4.4, 4.7.3, 6)."""

from pathlib import Path

from .bytecode import Instruction
from .fixed import MAX_CODE
from .program import Method, link


class _Reader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, count):
        end = self.pos + count
        if end > len(self.data):
            raise ValueError(f"Truncated class data at byte {self.pos}")
        part = self.data[self.pos:end]
        self.pos = end
        return part

    def number(self, size=2, signed=False):
        return int.from_bytes(self.take(size), "big", signed=signed)

    def finish(self):
        if self.pos != len(self.data):
            raise ValueError("Unexpected trailing class data")


def _pool(reader):
    count = reader.number()
    if count < 1:
        raise ValueError("Empty constant pool")
    pool = [None]
    while len(pool) < count:
        tag = reader.number(1)
        if tag == 1:
            item = bytes(reader.take(reader.number()))
        elif tag in (7, 8, 16, 19, 20):
            item = reader.number()
        elif tag in (9, 10, 11, 12, 17, 18):
            item = reader.number(), reader.number()
        elif tag in (3, 4, 5, 6, 15):
            item = reader.take({3: 4, 4: 4, 5: 8, 6: 8, 15: 3}[tag])
        else:
            raise ValueError(f"Unsupported constant pool tag {tag}")
        pool.append((tag, item))
        if tag in (5, 6):
            pool.append(None)
    if len(pool) != count:
        raise ValueError("Invalid constant pool size")
    return pool


_PLAIN = {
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
            # JVMS 6.5 branch offsets are signed and relative to the opcode byte.
            op, args = _BRANCH[opcode], (offset + reader.number(signed=True),)
        elif opcode in (0x10, 0x11):
            op = "bipush" if opcode == 0x10 else "sipush"
            args = (reader.number(opcode - 0x0f, signed=True),)
        elif opcode == 0x84:
            op, args = "iinc", (reader.number(1), reader.number(1, signed=True))
        elif opcode == 0xb8:
            op, args = "invokestatic", (reader.number(),)
        else:
            raise ValueError(f"Unsupported opcode 0x{opcode:02x} at byte {offset}")
        code.append(Instruction(offset, op, args))
        if len(code) > MAX_CODE:
            raise ValueError("Method exceeds instruction limit")
    return code


class ClassFile:
    def __init__(self, data):
        reader = _Reader(data)
        if reader.number(4) != 0xcafebabe:
            raise ValueError("Invalid class magic")
        minor, major = reader.number(), reader.number()
        if minor != 0 or not 52 <= major <= 65:
            raise ValueError(f"Unsupported class version {major}.{minor}")
        self.pool = _pool(reader)
        reader.number()
        self.owner = self._get(reader.number(), 7)
        reader.number()
        reader.take(2 * reader.number())
        for _ in range(reader.number()):
            reader.take(6)
            self._attributes(reader)
        self.methods = {}
        for _ in range(reader.number()):
            access = reader.number()
            name = self._text(reader.number())
            desc = self._text(reader.number())
            attrs = self._attributes(reader)
            if name == "<clinit>":
                raise ValueError("Static initialization is unsupported")
            if access & 0x0008 and "Code" in attrs:
                if name in self.methods:
                    raise ValueError("Overloaded static methods are unsupported")
                self.methods[name] = (desc, attrs["Code"])
        self._attributes(reader)
        reader.finish()

    def _get(self, index, tag):
        if not 0 < index < len(self.pool) or not self.pool[index] or self.pool[index][0] != tag:
            raise ValueError(f"Invalid constant pool reference {index} for tag {tag}")
        return self.pool[index][1]

    def _text(self, index):
        return self._get(index, 1).decode("ascii")

    def _attributes(self, reader):
        attrs = {}
        for _ in range(reader.number()):
            name = self._text(reader.number())
            if name == "Code" and name in attrs:
                raise ValueError("Duplicate Code attribute")
            attrs[name] = reader.take(reader.number(4))
        return attrs

    def _target(self, index):
        owner, name_type = self._get(index, 10)
        name_idx, desc_idx = self._get(name_type, 12)
        name = self._text(name_idx)
        if (self._get(owner, 7) != self.owner or self._text(desc_idx) != "(I)I"
                or name not in self.methods or self.methods[name][0] != "(I)I"):
            raise ValueError(f"Unsupported static call: {name}")
        return name

    def method(self, name):
        if name not in self.methods:
            raise ValueError(f"Unknown static method: {name}")
        desc, data = self.methods[name]
        reader = _Reader(data)
        stack, locals_ = reader.number(), reader.number()
        length = reader.number(4)
        if not 0 < length < 65536:
            raise ValueError(f"Invalid Code length {length}")
        code = decode(reader.take(length))
        if reader.number():
            raise ValueError("Exception handlers are unsupported")
        self._attributes(reader)
        reader.finish()
        calls = {row.args[0]: self._target(row.args[0]) for row in code if row.op == "invokestatic"}
        return Method(code, desc, calls, stack, locals_)

    def reachable(self, entry):
        pending = [entry]
        methods = {}
        while pending:
            name = pending.pop()
            if name in methods:
                continue
            method = self.method(name)
            methods[name] = method
            pending.extend(method.calls.values())
            if len(methods) > MAX_CODE:
                raise ValueError("Too many linked methods")
        return methods


def load_program(path: Path, name: str):
    return link(ClassFile(path.read_bytes()).reachable(name), name)
