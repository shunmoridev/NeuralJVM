# NeuralJVM

[English](README.md) · [入門チュートリアル](docs/tutorials/) · [7つの実験と結果](experiments/) · [開発ロードマップ](https://github.com/shunmoridev/NeuralJVM/issues/1)

JavaのバイトコードをTransformerで1命令ずつ実行する実験です。最初は **`add(3, 5)` が8を返すまで** を追います。

## クラス名でHelloWorldを起動する

リポジトリのルートで [uv](https://docs.astral.sh/uv/) を使ってコマンドを準備し、[サンプル](examples/hello-world/HelloWorld.java)をPixiのOpenJDK 25でコンパイルします。

```sh
uv tool install --python 3.12 .
pixi run -e jdk javac --release 25 -d . examples/hello-world/HelloWorld.java
neuraljvm HelloWorld
```

出力は `Hello, World!` の1行です。インストールを省く場合は、コンパイル後に `pixi run neuraljvm HelloWorld` でも試せます。起動時に外部のJavaは呼びません。

クラス自身が宣言した `private` 以外の `static void main(String[])` と `static void main()` に対応します。両方あれば前者に空の配列を渡します。文字列リテラルを `System.out.println(String)` で表示できます。インスタンスの `main`、アプリ引数、JARは未対応です。

[サンプルを追加する](docs/tutorials/build.md)ときは、[examples/](examples/) の下に `.java` を置いて `pixi run compile` を実行します。Pythonへの登録は不要です。コンパイルしたクラスは `pixi run neuraljvm -cp build/classes HelloWorld`、静的メソッドは `pixi run fixed Methods.twice 10` のように実行できます。

[4命令を追う教材](docs/tutorials/hello-world.md) · [コマンド代替エピック](https://github.com/shunmoridev/NeuralJVM/issues/11)

## まず2つの数を足す

[Pixi](https://pixi.prefix.dev/latest/installation/) を用意し、リポジトリのルートで実行します。初回にPythonとNumPyが入ります。CPUで動き、Javaやモデルの学習は不要です。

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

3を積む、5を積む、足す、返す。Javaの `return a + b;` はこの4命令になります。`pixi run demo` だけでも同じ入力で答えが出ます。

**[第1章でスタックの変化を見る →](docs/tutorials/java-to-weights.md)**

## 実験を順番に進める

最初の3章では [Arithmetic.java](examples/arithmetic/Arithmetic.java) から取り出した[命令列](examples/arithmetic/Arithmetic.javap)を使います。入力や命令を替えても重みは共通です。

| 章 | 試すコマンド | 結果 |
| --- | --- | --- |
| [1　スタックと足し算](docs/tutorials/java-to-weights.md) | `pixi run demo 3 5` | 8 |
| [2　引き算と値の順番](docs/tutorials/subtract.md) | `pixi run demo --op subtract 8 3` | 5 |
| [3　条件分岐](docs/tutorials/branch.md) | `pixi run demo --op max 3 5` | 5 |

第4章の前に一度だけ、次のコマンドを実行します。

```sh
pixi run compile
```

Pixiがプロジェクト用のOpenJDK 25を用意します。`compile` でクラスファイルと共通の重み `build/decoder.npz` を作り、`fixed` で読み込みます。実行時にJavaは起動しません。

| 章 | 試すコマンド | 結果 |
| --- | --- | --- |
| [4　ループで1からnまで足す](docs/tutorials/trace.md) | `pixi run fixed Sum.sum 10` | 55 |
| [5　複数の変数を更新する](docs/tutorials/fibonacci.md) | `pixi run fixed Numbers.fib 10` | 55 |
| [6　再帰で呼び出し元に戻る](docs/tutorials/calls-and-arrays.md) | `pixi run fixed Calls.sumRecursive 3` | 6 |
| [7　配列を読み書きする](docs/tutorials/arrays.md) | `pixi run fixed ArrayOps.sort "[3,-2,3,1]"` | `[-2, 1, 3, 3]` |

どの例も `--trace` で途中の様子を確認できます。Javaを編集したときは再度 `pixi run compile` を実行し、例えば `pixi run fixed Arithmetic.add 3 5` で新しいクラスを試せます。`demo` は配布時の命令列を使い続けます。

## 2つの実行方式を比較する

入門で使う**固定方式**は、プログラムを命令列として渡します。**専用方式**ではメソッドごとに命令を重みに組み込みます。以前の `demo` で試せたループの専用重みは `pixi run sum` で使えます。

```sh
pixi run sum 3 10 100
```

```text
sum(3) = 6  (30 steps)
sum(10) = 55  (86 steps)
sum(100) = 5050  (806 steps)
```

| コマンド | 何を確かめるか |
| --- | --- |
| `pixi run build` | `Sum.sum` 専用の重みを作り、Javaと40件照合する |
| `pixi run methods` | `twice`、`positive`、`sum` それぞれの専用重みを作る |
| `pixi run compare` | 固定重みを一度読み、3メソッドを切り替えてJavaと3,039件照合し、両方式を計測する |
| `pixi run test` | 配布した命令列とクラスファイルの一致、Javaとの照合を含むテストを実行する |

[Sum.java](examples/sum/Sum.java) で `n--;` を `n -= 2;` に変えて `pixi run build` を実行し、`pixi run sum --weights build/sum.npz 10` で試すと、`10 + 8 + 6 + 4 + 2` の結果は **30、46ステップ** になります。テストの前に元に戻してください。[重みの変化を調べた記録](experiments/001-sum/)には元のソースを変えずに再現する方法もあります。

## 手元のPython環境を使う

Python 3.10以上の仮想環境ならPixiを使わずに実行できます。

```sh
python -m pip install -r requirements.txt
python -m examples.arithmetic 3 5 --trace
```

手元でコンパイルする場合はOpenJDK 25の `bin` をPATHに追加するか、`JAVA_HOME` をJDKのルートに設定します。

```sh
python -m examples.fixed.build
python -m examples.fixed Arithmetic.add 3 5
python -m unittest discover -s tests -v
```

Windowsの [run.cmd](run.cmd) は引数なしで `add(3, 5)` を実行します。`run.cmd 8 3 --op subtract` で引き算、`run.cmd build` で合計専用の重みの再生成ができます。いずれも `.venv` のPythonを優先し、なければPATHの `python` を使います。

## 実装と対応範囲

- **固定方式**　[クラスの読み取り](neuraljvm/classfile/reader.py) → [命令の検査と変換](neuraljvm/program.py) → [固定重みでの実行](neuraljvm/fixed/runtime.py)。32ビット整数の加減算、条件分岐、同一クラス内の静的呼び出し（整数1引数・整数戻り値）、整数配列の一部に対応します。上限は連結後256命令、ローカル変数4個、スタック5段、呼び出し深さ32、配列ごとに16要素、標準で8,192ステップです。
- **専用方式**　[命令の読み取り](neuraljvm/bytecode.py) → [重みへの変換](neuraljvm/specialized/compiler.py) → [保存と読み込み](neuraljvm/specialized/weights.py) → [実行](neuraljvm/specialized/runtime.py)。9種類の命令、ローカル変数2個、スタック2段に対応します。サンプルの入力は −512〜500 で、桁あふれが起きない計算を対象にします。

Java 8〜25のクラスファイル（52.0〜69.0）の一部を読みます。プレビュー形式は未対応です。一般的なバイトコード検証、オブジェクト生成、例外処理、標準ライブラリには未対応です。自分で用意した信頼できる例を使ってください。

[ソースコードの読み方](neuraljvm/) · [設計とフォルダーの使い分け](docs/architecture.md) · [依存関係](pixi.toml) · [環境ごとのバージョン](pixi.lock)

## 参考資料とライセンス

[Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) と [Java仮想マシンの命令仕様](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-6.html) を参考にしました。

このプロジェクトのコードと同梱サンプルの重みは [Apache License 2.0](LICENSE) で配布します。
