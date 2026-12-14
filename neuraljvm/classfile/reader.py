from pathlib import Path

from .. import JAVA_RELEASE
from ..fixed.layout import MAX_CODE
from ..program import MAIN_PARAMETERS, Method, link
from .binary import _Reader, _modified_utf8, _pool
from .decoder import decode


# JVMS §4.1 assigns 52.0 to Java 8 and increments the major version each release.
MAX_MAJOR = JAVA_RELEASE + 44
ACC_PRIVATE = 0x0002
ACC_STATIC = 0x0008


class ClassFile:
    def __init__(self, data):
        reader = _Reader(data)
        if reader.number(4) != 0xcafebabe:
            raise ValueError("Invalid class magic")
        minor, major = reader.number(), reader.number()
        if minor != 0 or not 52 <= major <= MAX_MAJOR:
            raise ValueError(f"Unsupported class version {major}.{minor}")
        self.pool = _pool(reader)
        reader.number()
        self.owner = self._get(reader.number(), 7)
        self.name = self._text(self.owner)
        reader.number()
        reader.take(2 * reader.number())
        for _ in range(reader.number()):
            reader.take(6)
            self._attributes(reader)
        self.methods = {}
        mains = {}
        for _ in range(reader.number()):
            access = reader.number()
            name = self._text(reader.number())
            desc = self._text(reader.number())
            attrs = self._attributes(reader)
            if name == "<clinit>":
                raise ValueError("Static initialization is unsupported")
            if name == "main" and desc in MAIN_PARAMETERS:
                if desc in mains:
                    raise ValueError("Duplicate main method")
                mains[desc] = (access, attrs.get("Code"))
                continue
            if access & ACC_STATIC and "Code" in attrs:
                if name in self.methods:
                    raise ValueError("Overloaded static methods are unsupported")
                self.methods[name] = (desc, attrs["Code"])
        self.has_main = False
        for desc in MAIN_PARAMETERS:
            if desc not in mains:
                continue
            access, code = mains[desc]
            if access & ACC_PRIVATE:
                continue
            if access & ACC_STATIC and code is not None:
                if "main" in self.methods:
                    raise ValueError("Overloaded static methods are unsupported")
                self.methods["main"] = (desc, code)
                self.has_main = True
            # A selected instance main needs an object. Never fall back to another overload.
            break
        self._attributes(reader)
        reader.finish()

    def _get(self, index, tag):
        if not 0 < index < len(self.pool) or not self.pool[index] or self.pool[index][0] != tag:
            raise ValueError(f"Invalid constant pool reference {index} for tag {tag}")
        return self.pool[index][1]

    def _text(self, index):
        return _modified_utf8(self._get(index, 1))

    def _attributes(self, reader):
        attrs = {}
        for _ in range(reader.number()):
            name = self._text(reader.number())
            if name == "Code" and name in attrs:
                raise ValueError("Duplicate Code attribute")
            attrs[name] = reader.take(reader.number(4))
        return attrs

    def _target(self, index):
        owner, name, desc = self._member(index, 10)
        if (owner != self.name or desc != "(I)I"
                or name not in self.methods or self.methods[name][0] != "(I)I"):
            raise ValueError(f"Unsupported static call: {name}")
        return name

    def _member(self, index, tag):
        owner, name_type = self._get(index, tag)
        name, desc = self._get(name_type, 12)
        return self._text(self._get(owner, 7)), self._text(name), self._text(desc)

    def _console(self, code):
        literals = {}
        for offset, op, args in code:
            if op == "getstatic":
                if self._member(args[0], 9) != ("java/lang/System", "out", "Ljava/io/PrintStream;"):
                    raise ValueError(f"Only System.out is supported at byte {offset}")
            elif op in ("ldc", "ldc_w"):
                literals[args[0]] = self._text(self._get(args[0], 8))
            elif op == "invokevirtual":
                if self._member(args[0], 10) != ("java/io/PrintStream", "println", "(Ljava/lang/String;)V"):
                    raise ValueError(f"Only PrintStream.println(String) is supported at byte {offset}")
        return literals

    def method(self, name):
        if name not in self.methods:
            raise ValueError(f"Unknown static method: {name}")
        desc, data = self.methods[name]
        # JVMS SE 25 §4.7.3 defines the Code attribute layout, including the exception table.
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
        literals = self._console(code) if name == "main" and desc in MAIN_PARAMETERS else {}
        return Method(code, desc, calls, stack, locals_, literals)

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


def class_file_path(directory: Path, class_name: str) -> Path:
    parts = class_name.split(".")
    if class_name.endswith(".class") or not all(part.replace("$", "_").isidentifier() for part in parts):
        raise ValueError("Expected a class name without a path or .class suffix")
    return directory.joinpath(*parts).with_suffix(".class")


def load_program(path: Path, name: str):
    return link(ClassFile(path.read_bytes()).reachable(name), name)


def load_main(path: Path, class_name: str):
    cls = ClassFile(path.read_bytes())
    if cls.name != class_name.replace(".", "/"):
        raise ValueError(f"Expected {class_name}, found {cls.name}")
    if not cls.has_main:
        raise ValueError(f"{class_name} needs a non-private static void main(String[]) or main()")
    return link(cls.reachable("main"), "main")
