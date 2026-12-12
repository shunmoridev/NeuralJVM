# NeuralJVM

[English](README.md)

JavaのメソッドをTransformerの重みに変換し、1回の推論でバイトコードを1命令ずつ実行する実験です。最初の題材は、整数 `n` から 1 までを足すループです。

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
| `pixi run build` | 上記に OpenJDK 21 LTS を追加 | 重みを作り、Javaの結果と40件照合する |
| `pixi run test` | ビルドと同じ環境 | Javaとの照合を含む全テストを実行する |

Javaソースのコンパイルは `javac`、バイトコードの読み出しは `javap`、正解の計算は `java` が担当します。Pixiがプロジェクト内に3つとも用意するので、PC全体へのJDKのインストールや `JAVA_HOME` の手動設定は不要です。[手元のPython環境を使う方法](#手元のpython環境を使う)もあります。

## 一行変えてみる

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

重みを作る場合はJDKの `bin` をPATHに追加するか、`JAVA_HOME` をJDKのルートに設定します。標準はOpenJDK 21 LTSです。実行用のJREだけではビルドに必要なツールが揃いません。

```sh
python -m examples.sum.build
python -m examples.sum --weights build/sum.npz 10
```

Windowsの [run.cmd](run.cmd) と `run.cmd build` は、ルートの `.venv` を優先し、なければPATHの `python` を使います。これらはPixiとは独立して動きます。

`python -m unittest discover -s tests -v` でテストを実行できます。JDKが見つからない場合は再ビルドのテストだけを省略します。

## どこから読むか

| やりたいこと | 開く場所 |
| --- | --- |
| Javaのサンプルを動かす・増やす | [examples/sum/](examples/sum/) |
| Javaの命令を読み取る仕組みを調べる | [bytecode.py](neuraljvm/bytecode.py) |
| 命令を重みに変換する方法を調べる | [compiler.py](neuraljvm/compiler.py) |
| 1ステップの計算を追う | [runtime.py](neuraljvm/runtime.py) |
| 重みの入出力を確認する | [weights.py](neuraljvm/weights.py) |
| 機能の追加方法を決める | [設計とフォルダーの使い分け](docs/architecture.md) |
| 変更前後の測定結果を見る | [実験001](experiments/001-sum/) |

現在の対象は1メソッド、9種類の命令、ローカル変数2個、スタック2段です。サンプルの入力範囲は −512〜500 です。一般のクラスの読み込み、オブジェクト、例外、32ビット整数の桁あふれ、バイトコードの検証には未対応です。

## 参考資料とライセンス

[Percepta Transformer VM](https://github.com/Percepta-Core/transformer-vm) と [Java仮想マシンの命令仕様](https://docs.oracle.com/javase/specs/jvms/se19/html/jvms-6.html) を参考にしました。

このプロジェクトのコードと同梱サンプルの重みは [Apache License 2.0](LICENSE) で配布します。
