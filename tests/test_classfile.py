import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from examples.arithmetic import read_code
from examples.fixed.build import EXAMPLES
from examples.sum.build import OUTPUT
from neuraljvm.build import java_sources
from neuraljvm.bytecode import parse_method
from neuraljvm.classfile import ClassFile, decode, load_program
from neuraljvm.fixed import MAX_ARRAY, MAX_DEPTH, Decoder, execute, make_decoder
from neuraljvm.jdk import compile_java, disassemble, jdk_bin, reference
from neuraljvm.program import link


class ClassReaderTests(unittest.TestCase):
    def test_corrupt_data(self):
        for data in (b"", b"bad!"):
            with self.assertRaises(ValueError):
                ClassFile(data)
        for data in (b"\x84\x00", b"\xff", b"\xa7"):
            with self.assertRaises(ValueError):
                decode(data)


class JavaParityTests(unittest.TestCase):
    arithmetic = ("add", "subtract", "max")

    @classmethod
    def setUpClass(cls):
        try:
            jdk_bin()
        except FileNotFoundError as error:
            raise unittest.SkipTest(str(error)) from error
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        folder = TemporaryDirectory(dir=OUTPUT.parent)
        cls.addClassCleanup(folder.cleanup)
        cls.directory = Path(folder.name)
        compile_java(cls.directory, *java_sources([EXAMPLES]), Path(__file__).with_name("Oracle.java"))
        path = cls.directory / "model.npz"
        make_decoder().save(path)
        cls.model = Decoder.load(path)
        cls.oracle = reference(cls.directory, "Oracle")
        cls.programs = {}

    def program_for(self, name):
        if name not in self.programs:
            owner, method = name.split(".")
            path = self.directory / (owner + ".class")
            self.programs[name] = load_program(path, method)
        return self.programs[name]

    def evaluate(self, name, *args):
        return execute(self.model, self.program_for(name), *args)[0]

    def test_java_results(self):
        for row in self.oracle:
            kind, data = row.split(" ", 1)
            with self.subTest(row=row):
                if kind == "pair":
                    a, b, *answers = map(int, data.split())
                    for name, expected in zip(self.arithmetic, answers, strict=True):
                        self.assertEqual(self.evaluate(f"Arithmetic.{name}", a, b), expected, name)
                elif kind == "sort":
                    values, expected = map(json.loads, data.split("|"))
                    self.assertEqual(self.evaluate("ArrayOps.sort", values), expected)
                elif kind == "separate":
                    self.assertEqual(self.evaluate("ArrayOps.separate", [0], [0]), int(data))
                else:
                    n, *answers = map(int, data.split())
                    cases = {
                        "int": ["Methods.twice", "Numbers.increment", "Numbers.decrement",
                                "Numbers.afterOverflow", "Numbers.afterAddition", "Calls.twoCalls"],
                        "rec": ["Calls.sumRecursive", "Sum.sum"],
                        "fib": ["Numbers.fib"],
                    }
                    results = [self.evaluate(name, n) for name in cases[kind]]
                    self.assertEqual(results, answers)
                    if kind == "rec":
                        self.assertEqual(results[0], results[1])

    def test_shipped_arithmetic_matches_classfile(self):
        methods = ClassFile((self.directory / "Arithmetic.class").read_bytes())
        for name in self.arithmetic:
            with self.subTest(name=name):
                self.assertEqual(read_code(name), methods.method(name).code)

    def test_tutorial_results_and_steps(self):
        for name, args, length, expected in [
            ("Arithmetic.add", (3, 5), 4, (8, 4)),
            ("Arithmetic.subtract", (8, 3), 4, (5, 4)),
            ("Arithmetic.max", (3, 5), 7, (5, 5)),
            ("Sum.sum", (10,), 12, (55, 86)),
            ("Numbers.fib", (10,), 18, (55, 128)),
            ("Calls.sumRecursive", (3,), 11, (6, 31)),
            ("ArrayOps.sort", ([3, -2, 3, 1],), 41, ([-2, 1, 3, 3], 206)),
        ]:
            with self.subTest(name=name):
                program = self.program_for(name)
                self.assertEqual(len(program.tokens), length)
                self.assertEqual(execute(self.model, program, *args), expected)

    def test_classfile_matches_javap(self):
        for owner, names in {
            "Methods": ["twice", "positive"], "Sum": ["sum"],
            "Numbers": ["fib", "increment", "decrement", "afterOverflow", "afterAddition"],
            "Calls": ["twoCalls", "sumRecursive"],
        }.items():
            file = self.directory / (owner + ".class")
            listing = disassemble(self.directory, owner)
            for name in names:
                direct = ClassFile(file.read_bytes()).reachable(name)
                via_text = {}
                for target, method in direct.items():
                    code = parse_method(listing, f"public static int {target}(int);")
                    self.assertEqual(code, method.code)
                    via_text[target] = replace(method, code=code)
                with patch("subprocess.run", side_effect=AssertionError("No Java during inference")):
                    self.assertEqual(execute(self.model, load_program(file, name), 10),
                                     execute(self.model, link(via_text, name), 10))

    def test_java_25_target_and_version_boundaries(self):
        raw = (self.directory / "Sum.class").read_bytes()
        self.assertEqual(raw[:8], bytes.fromhex("cafebabe00000045"))
        for major in range(52, 70):
            with self.subTest(major=major):
                self.assertEqual(ClassFile(raw[:6] + major.to_bytes(2, "big") + raw[8:]).name, "Sum")
        for major, minor in ((51, 0), (70, 0), (69, 1), (69, 65535), (65, 65535)):
            data = raw[:4] + minor.to_bytes(2, "big") + major.to_bytes(2, "big") + raw[8:]
            with self.subTest(major=major, minor=minor), self.assertRaisesRegex(
                ValueError, rf"Unsupported class version {major}\.{minor}"
            ):
                ClassFile(data)

    def test_truncated_classfile(self):
        raw = (self.directory / "Numbers.class").read_bytes()
        for size in range(len(raw)):
            with self.assertRaises(ValueError):
                ClassFile(raw[:size])
        with self.assertRaisesRegex(ValueError, "Unknown static method"):
            ClassFile(raw).method("missing")

    def test_frames_and_array_bounds(self):
        with self.assertRaisesRegex(RuntimeError, "Call depth"):
            self.evaluate("Calls.sumRecursive", MAX_DEPTH + 1)
        self.assertEqual(self.evaluate("ArrayOps.get", [1, 2], 1), 2)
        self.assertEqual(self.evaluate("ArrayOps.put", [1, 2], 0), [9, 2])
        for name in ("ArrayOps.get", "ArrayOps.put"):
            for i in (-1, 2):
                with self.assertRaises(IndexError):
                    self.evaluate(name, [1, 2], i)
        with self.assertRaises(ValueError):
            self.evaluate("ArrayOps.sort", [1] * (MAX_ARRAY + 1))

    def test_full_capacity_sort(self):
        descending = list(range(MAX_ARRAY, 0, -1))
        self.assertEqual(self.evaluate("ArrayOps.sort", descending), sorted(descending))

    def test_array_disassembly(self):
        file = self.directory / "ArrayOps.class"
        methods = ClassFile(file.read_bytes())
        listing = disassemble(self.directory, "ArrayOps")
        for name, signature in {
            "sort": "int[] sort(int[])",
            "get": "int get(int[], int)",
            "put": "int[] put(int[], int)",
            "separate": "int separate(int[], int[])",
        }.items():
            code = parse_method(listing, f"public static {signature};")
            self.assertEqual(code, methods.method(name).code)
