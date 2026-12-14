import io
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from neuraljvm import JAVA_RELEASE
from neuraljvm.__main__ import main
from neuraljvm.classfile import ClassFile, load_main, load_program
from neuraljvm.fixed import execute, make_decoder
from neuraljvm.jdk import jdk_bin


ROOT = Path(__file__).resolve().parents[1]
HELLO = ROOT / "examples" / "hello-world" / "HelloWorld.java"


class CommandTests(unittest.TestCase):
    def test_missing_class(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["NoSuchExample"]), 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("NoSuchExample.class", err.getvalue())

    def test_invalid_command(self):
        for args in ([], ["../HelloWorld"], ["HelloWorld.class"], ["HelloWorld", "extra"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ex:
                main(args)
            self.assertEqual(ex.exception.code, 2)


class LauncherParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.jdk = jdk_bin()
        except FileNotFoundError as error:
            raise unittest.SkipTest(str(error)) from error
        (ROOT / "build").mkdir(exist_ok=True)
        folder = TemporaryDirectory(dir=ROOT / "build", prefix="launcher test ")
        cls.addClassCleanup(folder.cleanup)
        cls.directory = Path(folder.name)
        fixtures = cls.directory / "Fixtures.java"
        fixtures.write_text(r'''
            class DifferentName {
                public static void main(String[] args) {
                    if (args.length > 0) System.out.println("skipped");
                    String text = "日本語と🌏";
                    System.out.println(text);
                    System.out.println("");
                    System.out.println("one\ntwo\000end");
                    for (int i = 0; i < 2; i++) System.out.println("again");
                }
            }
            class Silent {
                public static void main(String[] args) {}
            }
            class PackageMain {
                static void main(String[] args) { System.out.println("package"); }
            }
            class NoArgs {
                protected static void main() { System.out.println("no arguments"); }
            }
            class Both {
                static void main() { System.out.println("no arguments"); }
                static void main(String[] args) { System.out.println("array"); }
            }
            class PrivateOverload {
                private static void main(String[] args) { System.out.println("private"); }
                static void main() { System.out.println("no arguments"); }
            }
            class Private {
                private static void main(String[] args) {}
            }
            class NotStatic {
                public void main(String[] args) {}
                static void main() { System.out.println("must not fall back"); }
            }
            class Helper {
                static void run() {}
            }
            class WrongType {
                public static int main(int arg) { return arg; }
            }
            class UnsupportedField {
                public static void main(String[] args) {
                    System.out.println("must not leak");
                    System.err.println("wrong stream");
                }
            }
            class UnsupportedCall {
                public static void main(String[] args) {
                    System.out.println(42);
                }
            }
            class Wide {
                static void padding() {
            ''' + "".join(f'System.out.println("unused {i}");' for i in range(140)) + '''
                }
                public static void main(String[] args) { System.out.println("wide"); }
            }
        ''', encoding="utf-8")
        subprocess.run([cls.jdk / "javac", "--release", str(JAVA_RELEASE),
                        "-encoding", "UTF-8", "-d", cls.directory,
                        fixtures, HELLO], check=True, timeout=30)

    def test_streams_and_exit_code(self):
        for name in ("HelloWorld", "Silent", "DifferentName", "Wide",
                     "PackageMain", "NoArgs", "Both", "PrivateOverload"):
            with self.subTest(name=name):
                java = subprocess.run([self.jdk / "java", "-cp", self.directory, name],
                                      capture_output=True, check=True, timeout=15)
                env = dict(os.environ, PYTHONPATH=str(ROOT), JAVA_HOME="", PATH="")
                cli = subprocess.run([sys.executable, "-m", "neuraljvm", name],
                                     cwd=self.directory, env=env, capture_output=True, timeout=15)
                self.assertEqual((cli.returncode, cli.stdout, cli.stderr),
                                 (java.returncode, java.stdout, java.stderr))

    def test_real_instruction_stream_and_shared_decoder(self):
        decoder = make_decoder()
        original = [m.copy() for block in decoder for m in block]
        hello = self.directory / "HelloWorld.class"
        codes = ClassFile(hello.read_bytes()).method("main").code
        self.assertEqual([r.op for r in codes], ["getstatic", "ldc", "invokevirtual", "return"])
        wide = ClassFile((self.directory / "Wide.class").read_bytes()).method("main")
        self.assertIn("ldc_w", [r.op for r in wide.code])
        with patch("subprocess.Popen", side_effect=AssertionError("No external JVM")):
            for name, expected in [
                ("HelloWorld", ["Hello, World!"]),
                ("Silent", []),
                ("Wide", ["wide"]),
                ("DifferentName", ["日本語と🌏", "", "one\ntwo\0end", "again", "again"]),
            ]:
                output = []
                program = load_main(self.directory / (name + ".class"), name)
                result, steps = execute(decoder, program, [], output=output.append)
                self.assertIsNone(result)
                self.assertEqual(output, expected)
                if name == "HelloWorld":
                    self.assertEqual(steps, 4)
        for before, after in zip(original, (m for b in decoder for m in b), strict=True):
            np.testing.assert_array_equal(before, after, strict=True)

    def test_reject_before_printing(self):
        for name in ("Private", "NotStatic", "Helper", "WrongType", "UnsupportedField", "UnsupportedCall"):
            out, err = io.StringIO(), io.StringIO()
            with self.subTest(name=name), redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main(["-cp", str(self.directory), name]), 1)
                self.assertEqual(out.getvalue(), "")
                self.assertIn("neuraljvm:", err.getvalue())
        with self.assertRaisesRegex(ValueError, "Expected Alias"):
            load_main(self.directory / "HelloWorld.class", "Alias")
        with self.assertRaisesRegex(ValueError, "Unsupported descriptor"):
            load_program(self.directory / "Helper.class", "run")

    def test_malformed_string_pool_entry(self):
        original = (self.directory / "HelloWorld.class").read_bytes()
        data = original.replace(b"Hello, World!", b"Hello,\x00World!")
        with self.assertRaisesRegex(ValueError, "modified UTF-8"):
            ClassFile(data).method("main")
