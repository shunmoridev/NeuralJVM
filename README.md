# NeuralJVM

**Running Java bytecode inside a Transformer.** · [日本語](README.ja.md) · [Tutorials (Japanese)](docs/tutorials/) · [Roadmap and results](https://github.com/shunmoridev/NeuralJVM/issues/1)

NeuralJVM runs a subset of Java bytecode with a recurrent Transformer. It can specialize the weights for a single method or keep the weights fixed and read instructions from a class file. Each pass executes one instruction.

```text
Specialized    method → weights for that method + arguments → result
Fixed          class file → instruction tokens + arguments + shared weights → result
```

The weights are constructed directly, without training. Once they are built, inference needs only Python and NumPy on a CPU. The JDK is used to build the weights and check the answers.

## Launch HelloWorld by class name

From the repository root, install the command with [uv](https://docs.astral.sh/uv/) and compile the [example](examples/hello-world/HelloWorld.java) with Pixi's JDK 25.

```sh
uv tool install --python 3.12 .
pixi run -e jdk javac --release 25 -d . examples/hello-world/HelloWorld.java
neuraljvm HelloWorld
```

This prints `Hello, World!`. Without installing the command, run `pixi run neuraljvm HelloWorld` after compilation. The launcher accepts one class directory via `-cp`. It looks for a non-private `static void main(String[])` or `static void main()` declared by the class. If both exist, it calls the first with an empty array. Instance main methods are unsupported. The decoder signals when to print each string, and the host writes the line. This covers `System.out.println(String)` for string literals. Application arguments, JARs and general Java library calls are outside this example.

To add a sample, put a `.java` file anywhere under [examples/](examples/) and run `pixi run compile`. No Python registration is needed. Launch a supported main class with `pixi run neuraljvm -cp build/classes HelloWorld` or call a static method with `pixi run fixed Methods.twice 10`. To compile selected files or build weights for one method, see `pixi run build --help` and the [sample guide (Japanese)](docs/tutorials/build.md).

[How the four instructions work (Japanese)](docs/tutorials/hello-world.md) · [Command compatibility epic](https://github.com/shunmoridev/NeuralJVM/issues/11)

## Try it

[Install Pixi](https://pixi.prefix.dev/latest/installation/) once, then run this from the repository root:

```sh
pixi run demo 3 10 100
```

```text
sum(3) = 6  (30 steps)
sum(10) = 55  (86 steps)
sum(100) = 5050  (806 steps)
```

Pixi prepares the environment on first use. [pixi.toml](pixi.toml) declares the dependencies and [pixi.lock](pixi.lock) records the resolved versions for each platform.

| Task | Environment | What it does |
| --- | --- | --- |
| `pixi run demo` | Python 3.12 + NumPy | Run the shipped weights without Java |
| `pixi run build` | Python 3.12 + NumPy + OpenJDK 25 LTS | Compile the example and check 40 inputs against Java |
| `pixi run test` | Same as build | Run the full test suite, including the JDK comparisons |

The build environment provides `javac` to compile Java, `javap` to read bytecode and `java` to compute reference answers. Pixi sets up these tools for the project without requiring a system JDK or a manual `JAVA_HOME` setting. [Already have Python?](#using-an-existing-python-environment)

## One decoder, different programs

```sh
pixi run compile
pixi run fixed Methods.twice 10 --trace
pixi run fixed Numbers.fib 10
pixi run fixed Calls.sumRecursive 10
pixi run fixed ArrayOps.sort "[3,-2,3,1]"
```

`compile` uses JDK 25 to build the [examples](examples/fixed/) under `build/classes/` and independently creates `build/decoder.npz`. Each `fixed` command reads that same file and a selected method without invoking Java. The results above are 20, 55, 55 and `[-2, 1, 3, 3]`. Use `--classes` to point at a different directory of compatible class files.

`pixi run methods` generates separate weights for three methods. `pixi run compare` loads the shared weights once, alternates those programs across 3,039 inputs checked against Java, and measures both approaches. See [experiment 003](https://github.com/shunmoridev/NeuralJVM/issues/3) for results.

## Change the Java code

In [Sum.java](examples/sum/Sum.java), change `n--;` to `n -= 2;`, then run:

```sh
pixi run build
pixi run demo --weights build/sum.npz 10
```

For input 10, the new loop adds 10 + 8 + 6 + 4 + 2 and returns **30 in 46 steps**. On OpenJDK 19 and 21 this edit changes one scalar in the `up` matrix. The [runtime](neuraljvm/specialized/runtime.py) stays the same.

The build runs the Java reference program for 40 inputs and writes `build/sum.npz` only after all results match. The default command always runs the [shipped weights](examples/sum/sum.npz). Restore the original Java source before running the regression tests.

## Using an existing Python environment

With Python 3.10+ in a virtual environment, you can skip Pixi:

```sh
python -m pip install -r requirements.txt
python -m examples.sum 3 10 100
```

To rebuild locally, set `JAVA_HOME` to a full JDK or put its `bin` directory on PATH. A JRE alone lacks the build tools. OpenJDK 25 LTS is the reference version.

```sh
python -m examples.sum.build
python -m examples.sum --weights build/sum.npz 10
```

On Windows, `run.cmd` and `run.cmd build` use `.venv\Scripts\python.exe` or fall back to `python` on PATH. These commands use your local environment independently of Pixi.

Run `python -m unittest discover -s tests -v` for local tests. Rebuild tests are skipped if no JDK is found.

## Scope

The specialized demo accepts −512 through 500 and uses nine opcodes, two integer locals and two stack slots. It assumes no signed overflow.

The fixed decoder supports selected static methods with signed 32-bit addition, subtraction, increments, branches, same-class calls with one integer argument and result, and small integer arrays. Limits are 256 linked instructions, four locals, five operand slots, 32 nested calls, 16 elements per array and 8,192 steps by default. The class reader targets a subset of Java 8–25 class files (52.0–69.0) and rejects preview versions. Use trusted examples. This research prototype lacks general verification, object allocation, exception handling and standard library support.

## Repository

| Path | Purpose |
| --- | --- |
| [neuraljvm/](neuraljvm/) | Bytecode parser, compiler, weight format and inference |
| [examples/sum/](examples/sum/) | Runnable demo, Java reference and small reference weights |
| [tests/](tests/) | Compiler, runtime and JDK comparison tests |
| [experiments/](experiments/) | Reproducible experiment notes |
| [docs/tutorials/](docs/tutorials/) | Hands-on lessons in Japanese |
| [docs/architecture.md](docs/architecture.md) | Design and extension guide in Japanese |
| `build/` | Local generated files, ignored by Git |

## References and license

The implementation draws on [Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) and the [Java Virtual Machine instruction set](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-6.html).

The project code and included example weights are distributed under the [Apache License 2.0](LICENSE).
