import os
import shutil
import subprocess
from pathlib import Path

from . import JAVA_RELEASE


def jdk_bin() -> Path:
    if home := os.environ.get("JAVA_HOME"):
        return Path(home) / "bin"
    if javac := shutil.which("javac"):
        return Path(javac).resolve().parent
    if os.name == "nt":
        project = Path(__file__).resolve().parents[1]
        for home in (project / ".pixi/envs/jdk/Library/lib/jvm",
                     Path.home() / ".jdks" / f"openjdk-{JAVA_RELEASE}"):
            if (home / "bin/javac.exe").is_file():
                return home / "bin"
    raise FileNotFoundError(
        f"Use pixi run build or select JDK {JAVA_RELEASE} via JAVA_HOME or PATH"
    )


def compile_java(directory: Path, *sources: Path) -> None:
    subprocess.run([jdk_bin() / "javac", "--release", str(JAVA_RELEASE),
                    "-proc:none", "-g:none", "-d", directory,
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
