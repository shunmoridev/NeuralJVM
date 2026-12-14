from pathlib import Path

from neuraljvm.bytecode import Instruction, parse_method


SOURCE = Path(__file__).with_name("Arithmetic.java")


def read_code(name: str) -> list[Instruction]:
    listing = SOURCE.with_suffix(".javap").read_text(encoding="utf-8")
    return parse_method(listing, f"public static int {name}(int, int);")
