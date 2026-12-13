from pathlib import Path

from examples.methods.build import HERE as METHODS
from examples.sum.build import OUTPUT, SOURCE
from neuraljvm.fixed import make_decoder
from neuraljvm.jdk import compile_java


HERE = Path(__file__).parent
SOURCES = (SOURCE, METHODS / "Methods.java", HERE / "Numbers.java",
           HERE / "Calls.java", HERE / "ArrayOps.java")
CLASSES = OUTPUT.parent / "classes"
MODEL = OUTPUT.parent / "decoder.npz"


def main():
    CLASSES.mkdir(parents=True, exist_ok=True)
    compile_java(CLASSES, *SOURCES)
    make_decoder().save(MODEL)
    print("Saved build/decoder.npz and build/classes/*.class")


if __name__ == "__main__":
    main()
