from pathlib import Path

from neuraljvm.build import build


EXAMPLES = Path(__file__).resolve().parents[1]
OUTPUT = EXAMPLES.parent / "build"
CLASSES = OUTPUT / "classes"
MODEL = OUTPUT / "decoder.npz"


def main():
    build([EXAMPLES], OUTPUT, decoder=True)


if __name__ == "__main__":
    main()
