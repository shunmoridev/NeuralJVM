# NeuralJVM

[English](README.md) · [はじめてのNeuralJVM（全6章）](docs/tutorials/) · [ロードマップと実験結果](https://github.com/shunmoridev/NeuralJVM/issues/1)

JavaのバイトコードをTransformerで1命令ずつ実行する実験です。メソッドごとに専用の重みを作る方式と、重みを固定して入力する命令列を切り替える方式を試せます。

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

## まず動かす

実行に必要なのはPython 3.10以上とNumPyです。CPUで動き、Javaのインストールやモデルの学習は不要です。

[Pixiをインストール](https://pixi.prefix.dev/latest/installation/)したら、リポジトリのルートで次のコマンドを実行します。初回は必要な環境を自動で準備します。

```sh
pixi run demo 3 10 100
```

```text
sum(3) = 6  (30 steps)
sum(10) = 55  (86 steps)
sum(100) = 5050  (806 steps)
```

`sum(3)` では、合計が 0 → 3 → 5 → 6 と変わります。変数の読み書き、条件の判定、ループ先への移動も1命令ずつ進むので、答えが出るまでに30ステップかかります。

## 何がインストールされるか

依存関係は [pixi.toml](pixi.toml) に宣言し、環境ごとの具体的なバージョンを [pixi.lock](pixi.lock) に記録しています。

| コマンド | 使う環境 | 処理 |
| --- | --- | --- |
| `pixi run demo` | Python 3.12 と NumPy | 配布用の重みを使って計算する |
| `pixi run build` | 上記に OpenJDK 25 LTS を追加 | 重みを作り、Javaの結果と40件照合する |
| `pixi run test` | ビルドと同じ環境 | Javaとの照合を含む全テストを実行する |

Javaソースのコンパイルは `javac`、バイトコードの読み出しは `javap`、正解の計算は `java` が担当します。Pixiがプロジェクト内に3つとも用意するので、PC全体へのJDKのインストールや `JAVA_HOME` の手動設定は不要です。[手元のPython環境を使う方法](#手元のpython環境を使う)もあります。

## 同じ重みで違うプログラムを動かす

```sh
pixi run compile
pixi run fixed Methods.twice 10 --trace
pixi run fixed Numbers.fib 10
pixi run fixed Calls.sumRecursive 10
pixi run fixed ArrayOps.sort "[3,-2,3,1]"
```

`compile` は [サンプル](examples/fixed/) のクラスファイルと、プログラムに依存しない共通の重み `build/decoder.npz` を用意します。`fixed` はその重みと指定した `.class` を直接読み、Javaを起動せずに実行します。上の答えは順に20、55、55、`[-2, 1, 3, 3]` です。

3メソッド分の専用の重みを作るには `pixi run methods`、共通の重みを一度読み込んで使い回し、両方式を比較するには `pixi run compare` を実行します。[実験003の測定結果](https://github.com/shunmoridev/NeuralJVM/issues/3)も参照してください。

## 合計専用の重みを一行の変更で作り直す

[Sum.java](examples/sum/Sum.java) の `n--;` を `n -= 2;` に変えて、次の順に実行します。

```sh
pixi run build
pixi run demo --weights build/sum.npz 10
```

10 + 8 + 6 + 4 + 2 を計算するため、結果は **30、46ステップ** になります。OpenJDK 19と21の両方で、変わった重みは1要素でした。

- `examples/sum/sum.npz` は配布用の見本です。通常の起動では常にこちらを読みます。
- `build/sum.npz` は手元で作った重みです。Javaでの実行結果と40件すべて一致したときに更新します。

テストの前に `Sum.java` を元に戻してください。

## 手元のPython環境を使う

Python 3.10以上の仮想環境があれば、Pixiを使わずに実行できます。

```sh
python -m pip install -r requirements.txt
python -m examples.sum 3 10 100
```

重みを作る場合はJDKの `bin` をPATHに追加するか、`JAVA_HOME` をJDKのルートに設定します。標準はOpenJDK 25 LTSです。実行用のJREだけではビルドに必要なツールが揃いません。

```sh
python -m examples.sum.build
python -m examples.sum --weights build/sum.npz 10
```

Windowsの [run.cmd](run.cmd) と `run.cmd build` は、ルートの `.venv` を優先し、なければPATHの `python` を使います。これらはPixiとは独立して動きます。

`python -m unittest discover -s tests -v` でテストを実行できます。JDKが見つからない場合は再ビルドのテストだけを省略します。

## どこから読むか

[ソースコードの読み方](neuraljvm/) では、10を2倍にする例でJavaから実行結果までを追えます。

| やりたいこと | 開く場所 |
| --- | --- |
| Javaのサンプルを動かす・増やす | [examples/sum/](examples/sum/) |
| Javaの命令を読み取る仕組みを調べる | [bytecode.py](neuraljvm/bytecode.py) |
| クラスファイルから直接読み取る | [classfile/reader.py](neuraljvm/classfile/reader.py) |
| 固定した重みで命令を実行する | [fixed/runtime.py](neuraljvm/fixed/runtime.py) |
| 命令を重みに変換する方法を調べる | [specialized/compiler.py](neuraljvm/specialized/compiler.py) |
| 1ステップの計算を追う | [specialized/runtime.py](neuraljvm/specialized/runtime.py) |
| 重みの入出力を確認する | [specialized/weights.py](neuraljvm/specialized/weights.py) |
| 機能の追加方法を決める | [設計とフォルダーの使い分け](docs/architecture.md) |
| 変更前後の測定結果を見る | [実験001](experiments/001-sum/) |

## 対応範囲

専用方式は9種類の命令、ローカル変数2個、スタック2段に対応します。サンプルの入力は −512〜500 で、桁あふれが起きない計算を対象にします。

固定方式は32ビットの整数加減算、条件分岐、同一クラスの整数1引数・整数戻り値の静的呼び出し、整数配列の一部に対応します。上限は連結後256命令、ローカル変数4個、スタック5段、呼び出し深さ32、配列ごとに16要素、標準で8,192ステップです。Java 8〜25のクラスファイル（52.0〜69.0）の一部を読みます。プレビュー形式は未対応です。一般的なバイトコード検証、オブジェクト生成、例外処理、標準ライブラリには未対応です。自分で用意した信頼できる例を使ってください。

## 参考資料とライセンス

[Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) と [Java仮想マシンの命令仕様](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-6.html) を参考にしました。

このプロジェクトのコードと同梱サンプルの重みは [Apache License 2.0](LICENSE) で配布します。
