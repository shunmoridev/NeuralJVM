import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from examples.fixed import build as fixed_build
from neuraljvm.__main__ import main
from neuraljvm.build import build, java_sources, save_specialized
from neuraljvm.bytecode import Instruction
from neuraljvm.classfile import load_program
from neuraljvm.fixed import Decoder, execute
from neuraljvm.jdk import jdk_bin
from neuraljvm.runtime import run
from neuraljvm.weights import Weights


class BuildTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="java build ")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.out = self.base / "out"

    def test_decoder_only_without_java(self):
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected JDK call")):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["build", "--decoder", "-d", str(self.out)]), 0)
        Decoder.load(self.out / "decoder.npz")
        self.assertFalse((self.out / "classes").exists())

    def test_invalid_paths_and_overlapping_inputs(self):
        with self.assertRaisesRegex(ValueError, "No Java sources"):
            java_sources([self.base])
        with self.assertRaisesRegex(ValueError, "Expected a Java"):
            java_sources([self.base / "Missing.java"])
        source = self.base / "Example.java"
        source.touch()
        self.assertEqual(java_sources([self.base, source]), (source.resolve(),))

    def test_failed_comparison_preserves_weights(self):
        output = self.base / "previous.npz"
        output.write_bytes(b"previous")
        code = [Instruction(0, "iload_0", ()), Instruction(1, "ireturn", ())]
        with self.assertRaisesRegex(ValueError, "model=10, Java=11"):
            save_specialized(code, output, [(10, 11)])
        self.assertEqual(output.read_bytes(), b"previous")


class JavaBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            jdk_bin()
        except FileNotFoundError as error:
            raise unittest.SkipTest(str(error)) from error

    def setUp(self):
        folder = TemporaryDirectory(prefix="new sample ")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.out = self.base / "out"
        self.src = self.base / "examples" / "new" / "nested" / "Extra.java"
        self.src.parent.mkdir(parents=True)
        self.src.write_text("""package custom;
public class Extra {
    public static int fourTimes(int n) {
        int twice = n + n;
        return twice + twice;
    }
    public static int pair(int a, int b) { return a + b; }
    public static int unsupported(int n) { return n * n; }
}""", encoding="utf-8")

    def test_compile_discovers_new_java_file_without_registration(self):
        with patch.multiple(fixed_build, EXAMPLES=self.base / "examples", OUTPUT=self.out):
            with redirect_stdout(io.StringIO()):
                fixed_build.main()
        self.src.unlink()
        result = subprocess.run(
            [sys.executable, "-m", "examples.fixed", "custom.Extra.pair", "3", "5",
             "--classes", self.out / "classes", "--weights", self.out / "decoder.npz"],
            check=True, capture_output=True, text=True, timeout=15,
        )
        self.assertIn("custom.Extra.pair = 8", result.stdout)

    def test_bake_and_repeat_after_source_change(self):
        args = ["build", str(self.src), "--bake", "fourTimes", "-d", str(self.out)]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(args), 0)
        weights = self.out / "methods" / "custom.Extra.fourTimes.npz"
        self.assertEqual(run(Weights.load(weights), 7)[0], 28)
        self.src.write_text(self.src.read_text().replace("twice + twice", "twice + n"))
        with redirect_stdout(io.StringIO()):
            build([self.src.parent], self.out, method="custom.Extra.fourTimes", decoder=True)
        self.assertEqual(run(Weights.load(weights), 7)[0], 21)
        program = load_program(self.out / "classes/custom/Extra.class", "fourTimes")
        self.assertEqual(execute(Decoder.load(self.out / "decoder.npz"), program, 7)[0], 21)

    def test_invalid_build_does_not_replace_previous_outputs(self):
        with redirect_stdout(io.StringIO()):
            build([self.src], self.out, method="fourTimes")
        before = {file: file.read_bytes() for file in self.out.rglob("*") if file.is_file()}
        for method, error in [("missing", "No static method"), ("pair", "Expected static int"),
                              ("unsupported", "Unsupported opcode")]:
            with self.subTest(method=method), self.assertRaisesRegex(ValueError, error):
                build([self.src], self.out, method=method)
        self.src.write_text("not a Java class")
        result = subprocess.run(
            [sys.executable, "-m", "neuraljvm", "build", self.src, "--bake", "fourTimes", "-d", self.out],
            capture_output=True, timeout=45,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"javac", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertEqual(before, {file: file.read_bytes() for file in self.out.rglob("*") if file.is_file()})

    def test_selection_is_limited_to_current_compilation(self):
        other = self.src.with_name("Other.java")
        other.write_text("class Other { static int fourTimes(int n) { return n; } }")
        with self.assertRaisesRegex(ValueError, "Ambiguous method"):
            build([self.src.parent], self.out, method="fourTimes")
        with redirect_stdout(io.StringIO()):
            main(["build", str(other), "--bake", "Other.fourTimes", str(self.src), "-d", str(self.out)])
        self.assertEqual(run(Weights.load(self.out / "methods/Other.fourTimes.npz"), 7)[0], 7)
        with self.assertRaisesRegex(ValueError, "No static method"):
            build([self.src], self.out, method="Other.fourTimes")
