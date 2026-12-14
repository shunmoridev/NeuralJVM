"""Reader for a bounded subset of Java 25 class files (JVMS §§4.4, 4.7.3, 6)."""

from .decoder import decode
from .reader import ClassFile, class_file_path, load_main, load_program

__all__ = ["ClassFile", "class_file_path", "decode", "load_main", "load_program"]
