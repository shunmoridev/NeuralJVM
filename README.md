# NeuralJVM

**Running Java bytecode inside a Transformer.** · [日本語](README.ja.md)

NeuralJVM converts the bytecode of one Java method into the weights of a small recurrent Transformer. Each pass executes one instruction. The included example sums the integers from `n` down to `1` using a loop.

```text
Sum.java → javac → Sum.class → javap → NeuralJVM compiler → sum.npz
                                                             ↓
                                      integer input → Transformer → result
```

The weights are constructed directly, without training. Once they are built, inference needs only Python and NumPy on a CPU. The JDK is used to build the weights and check the answers.

## Try it

From the repository root, using Python 3.10+ in a virtual environment:

```sh
python -m pip install -r requirements.txt
python -m examples.sum 3 10 100
```

```text
sum(3) = 6  (30 steps)
sum(10) = 55  (86 steps)
sum(100) = 5050  (806 steps)
```

On Windows, `run.cmd` also runs the example. It prefers `.venv\Scripts\python.exe` and falls back to `python` on your PATH.

## Change the Java code

In [Sum.java](examples/sum/Sum.java), change `n--;` to `n -= 2;`. With a JDK on PATH or `JAVA_HOME` set, run:

```sh
python -m examples.sum.build
python -m examples.sum --weights build/sum.npz 10
```

For input 10, the new loop adds 10 + 8 + 6 + 4 + 2 and returns **30 in 46 steps**. On OpenJDK 19 this edit changes one scalar in the `up` matrix. The [runtime](neuraljvm/runtime.py) stays the same.

The build runs the Java reference program for 40 inputs and writes `build/sum.npz` only after all results match. The default command always runs the [shipped weights](examples/sum/sum.npz). Restore the original Java source before running the regression tests.

## Scope

This prototype specializes a single method at build time. It supports the nine opcodes used by the example, two integer locals and a two-slot operand stack. The example accepts −512 through 500. It does not implement class loading, objects, exceptions, Java integer overflow or general bytecode verification.

## Repository

| Path | Purpose |
| --- | --- |
| [neuraljvm/](neuraljvm/) | Bytecode parser, compiler, weight format and inference |
| [examples/sum/](examples/sum/) | Runnable demo, Java reference and small reference weights |
| [tests/](tests/) | Compiler, runtime and JDK comparison tests |
| [experiments/001-sum/](experiments/001-sum/) | Reproducible experiment and measurements |
| [docs/architecture.md](docs/architecture.md) | Design and extension guide in Japanese |
| `build/` | Local generated files, ignored by Git |

Run `python -m unittest discover -s tests -v`. Rebuild tests are skipped if no JDK is found.

## References and license

The implementation draws on [Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) and the [Java Virtual Machine instruction set](https://docs.oracle.com/javase/specs/jvms/se19/html/jvms-6.html).

The project code and included example weights are distributed under the [Apache License 2.0](LICENSE).
