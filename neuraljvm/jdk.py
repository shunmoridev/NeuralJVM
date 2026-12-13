import os
import shutil
import subprocess
from pathlib import Path


def jdk_bin() -> Path:
    if home := os.environ.get("JAVA_HOME"):
        return Path(home) / "bin"
    if javac := shutil.which("javac"):
        return Path(javac).resolve().parent
    local_bin = Path.home() / ".jdks" / "openjdk-19" / "bin"
    if os.name == "nt" and (local_bin / "javac.exe").is_file():
        return local_bin
    raise FileNotFoundError("Use pixi run build, set JAVA_HOME or add a JDK to PATH")


def compile_java(directory: Path, *sources: Path) -> None:
    subprocess.run([jdk_bin() / "javac", "-proc:none", "-g:none", "-d", directory,
                    *sources], check=True, timeout=30)


def disassemble(directory: Path, class_name: str) -> str:
    return subprocess.check_output(
        [jdk_bin() / "javap", "-c", "-classpath", directory, class_name],
        text=True, timeout=30,
    )


def reference(directory: Path, class_name: str, *args: int) -> list[str]:
    return subprocess.check_output(
        [jdk_bin() / "java", "-cp", directory, class_name, *map(str, args)],
        text=True, timeout=10,
    ).splitlines()
