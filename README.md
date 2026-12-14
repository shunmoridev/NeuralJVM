# NeuralJVM

**Running Java bytecode inside a Transformer.** · [日本語](README.ja.md) · [Tutorials](docs/tutorials/) · [Experiments](experiments/) · [Development roadmap](https://github.com/shunmoridev/NeuralJVM/issues/1)

Start with **`add(3, 5)`**. NeuralJVM runs a subset of Java bytecode on a recurrent Transformer. Each pass executes one instruction. The weights are constructed directly, without training.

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

## Follow one addition

[Install Pixi](https://pixi.prefix.dev/latest/installation/) and run the following command from the repository root. Pixi sets up Python and NumPy on first use. All you need is a CPU.

```sh
pixi run demo 3 5 --trace
```

```text
1  pc=0  iload_0    top=3
2  pc=1  iload_1    top=5
3  pc=2  iadd       top=8
4  pc=3  ireturn    top=8
add(3, 5) = 8  (4 steps)
```

Java's `return a + b;` takes four instructions. Load the first argument, load the second, add the top two values, then return the result. `pixi run demo` uses 3 and 5 by default.

## Seven experiments

The first three use the [bytecode listing](examples/arithmetic/Arithmetic.javap) shipped with [Arithmetic.java](examples/arithmetic/Arithmetic.java). You can run them without a JDK. Follow the linked lessons in Japanese or compare your results with the [experiment notes](experiments/).

| Lesson | Command | Result |
| --- | --- | --- |
| [1. Add two values on the stack](docs/tutorials/java-to-weights.md) | `pixi run demo 3 5` | 8 |
| [2. Check operand order with subtraction](docs/tutorials/subtract.md) | `pixi run demo --op subtract 8 3` | 5 |
| [3. Choose a branch](docs/tutorials/branch.md) | `pixi run demo --op max 3 5` | 5 |

Before lesson 4, run this once.

```sh
pixi run compile
```

Pixi provides OpenJDK 25 to compile the examples into `build/classes/`. The same task builds a shared decoder at `build/decoder.npz`. Each `fixed` command reads that decoder and a class file without starting Java.

| Lesson | Command | Result |
| --- | --- | --- |
| [4. Sum 1 through n in a loop](docs/tutorials/trace.md) | `pixi run fixed Sum.sum 10` | 55 |
| [5. Update several local variables](docs/tutorials/fibonacci.md) | `pixi run fixed Numbers.fib 10` | 55 |
| [6. Return from a recursive call](docs/tutorials/calls-and-arrays.md) | `pixi run fixed Calls.sumRecursive 3` | 6 |
| [7. Read and write array elements](docs/tutorials/arrays.md) | `pixi run fixed ArrayOps.sort "[3,-2,3,1]"` | `[-2, 1, 3, 3]` |

Add `--trace` to inspect each step. After editing `Arithmetic.java`, run `pixi run compile` and `pixi run fixed Arithmetic.add 3 5` to try your changes. The introductory `demo` always reads the shipped listing. Use `--classes` with `fixed` to read your own compatible classes.

## Compare two execution models

The seven lessons use fixed weights and pass in the program. You can also specialize the weights for a single method.

```text
Fixed          class file or listing → instruction tokens + arguments + shared weights → result
Specialized    method → weights for that method + arguments → result
```

The original loop demo now runs with `pixi run sum 3 10 100`. It reads the [shipped weights](examples/sum/sum.npz) and returns 6, 55 and 5,050.

| Task | What it does |
| --- | --- |
| `pixi run build` | Build specialized weights for `Sum.sum` and check 40 inputs against Java |
| `pixi run methods` | Build separate weights for `twice`, `positive` and `sum` |
| `pixi run compare` | Load the fixed decoder once, alternate three programs, check 3,039 results against Java and measure both approaches |
| `pixi run test` | Run the full suite, including comparisons of shipped bytecode, compiled classes and Java results |

To change the loop, replace `n--;` with `n -= 2;` in [Sum.java](examples/sum/Sum.java). Run `pixi run build` and then `pixi run sum --weights build/sum.npz 10`. The loop now adds 10 + 8 + 6 + 4 + 2 and returns **30 in 46 steps**. The [original experiment](experiments/001-sum/) found that this edit changed one scalar in the `up` matrix. Restore the source before running regression tests.

## Using an existing Python environment

With Python 3.10+ in a virtual environment, you can skip Pixi.

```sh
python -m pip install -r requirements.txt
python -m examples.arithmetic 3 5 --trace
```

To compile locally, set `JAVA_HOME` to a full JDK or put its `bin` directory on PATH. OpenJDK 25 LTS is the reference version.

```sh
python -m examples.fixed.build
python -m examples.fixed Arithmetic.add 3 5
python -m unittest discover -s tests -v
```

On Windows, [run.cmd](run.cmd) defaults to `add(3, 5)`. Try `run.cmd 8 3 --op subtract` for subtraction or `run.cmd build` to rebuild the specialized loop weights. These commands use `.venv\Scripts\python.exe` or fall back to `python` on PATH.

## Scope

The fixed decoder supports selected static methods with signed 32-bit addition, subtraction, increments, branches, same-class calls with one integer argument and result, and small integer arrays. Limits are 256 linked instructions, four locals, five operand slots, 32 nested calls, 16 elements per array and 8,192 steps by default. The class reader targets a subset of Java 8–25 class files (52.0–69.0) and rejects preview versions. Use trusted examples. This research prototype lacks general verification, object allocation, exception handling and standard library support.

The specialized loop demo accepts −512 through 500 and uses nine opcodes, two integer locals and two stack slots. It assumes no signed overflow.

## Repository

| Path | Purpose |
| --- | --- |
| [examples/arithmetic/](examples/arithmetic/) | First three lessons, Java source and shipped bytecode listing |
| [examples/fixed/](examples/fixed/) | Class file runner and samples for later lessons |
| [examples/sum/](examples/sum/) | Loop source, specialized runtime example and weights |
| [neuraljvm/](neuraljvm/) | Bytecode parser, compiler, weight format and inference |
| [tests/](tests/) | Compiler, runtime and JDK comparison tests |
| [experiments/](experiments/) | Reproducible measurements |
| [docs/tutorials/](docs/tutorials/) | Hands-on lessons in Japanese |
| [docs/architecture.md](docs/architecture.md) | Design and extension guide in Japanese |
| [pixi.toml](pixi.toml) and [pixi.lock](pixi.lock) | Dependencies and resolved versions by platform |
| `build/` | Local generated files, ignored by Git |

## References and license

The implementation draws on [Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) and the [Java Virtual Machine instruction set](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-6.html).

The project code and included example weights are distributed under the [Apache License 2.0](LICENSE).
