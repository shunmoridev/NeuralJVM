from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from neuraljvm.compiler import bake
from neuraljvm.fixed import Decoder, WIDTH, execute, make_decoder
from neuraljvm.program import Method, link
from neuraljvm.runtime import run

from .build import INPUTS, OUTPUT, cases


def timed(fn, repeats=5):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        fn()
        times.append(1000 * (perf_counter() - start))
    return median(times)


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        folder = Path(tmp)
        path = folder / "fixed.npz"
        make_decoder().save(path)
        model = Decoder.load(path)
        original = [matrix.copy() for block in model for matrix in block]
        data = list(cases(folder))
        programs = {name: link({name: Method(code)}, name) for name, code, _ in data}
        print(f"fixed: {path.stat().st_size} B, generation {timed(make_decoder):.3f} ms")
        for i, n in enumerate(INPUTS):
            for name, _, answers in data[i % len(data):] + data[:i % len(data)]:
                actual, _ = execute(model, programs[name], n)
                if answers[i] != actual:
                    raise ValueError(f"{name}({n}) expected {answers[i]}, got {actual}")
        print(f"fixed: {len(data) * len(INPUTS)} Java matches")
        for name, code, _ in data:
            weights = bake(code)
            weights.save(path)
            program = programs[name]
            size = program.keys.nbytes + program.tokens.nbytes
            print(f"{name}: specialized {path.stat().st_size} B, generation "
                  f"{timed(lambda: bake(code)):.3f} ms, fixed program input {size} B")
            budget = 4096
            for label, fn, history in [
                ("specialized", lambda: run(weights, 100, budget), budget * 3 * 8),
                ("fixed", lambda: execute(model, program, 100, budget=budget),
                 (budget + 1) * (WIDTH + 2) * 8),
            ]:
                print(f"  {label}: value, steps = {fn()}, {timed(fn):.3f} ms, KV {history} B")
        for a, b in zip(original, (m for block in model for m in block), strict=True):
            np.testing.assert_array_equal(a, b, strict=True)
        print("All fixed matrices unchanged")


if __name__ == "__main__":
    main()
