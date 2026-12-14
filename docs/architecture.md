# NeuralJVM の設計とフォルダーの使い分け

[日本語トップ](../README.ja.md) · [English](../README.md) · [入門教材](tutorials/) · [ロードマップ](https://github.com/shunmoridev/NeuralJVM/issues/1)

[ソースコードの読み方](../neuraljvm/) では、同じ足し算を2つの方式で追えます。

## 最初の4命令

[第1章](tutorials/java-to-weights.md)の `pixi run demo 3 5` と、コンパイル後の `pixi run fixed Arithmetic.add 3 5` はどちらも固定方式です。違いは命令列の読み取り方です。

```text
demo   Arithmetic.javap → bytecode.parse_method → Method
fixed  Arithmetic.class → classfile.ClassFile   → Method
                                                 ↓
                                  program.link → fixed.execute → 8
```

[demo](../examples/arithmetic/__main__.py) は配布した `javap -c` の出力から2引数のメソッドを読み、`make_decoder()` で重みを組み立てます。[fixed](../examples/fixed/__main__.py) はコンパイル済みのクラスと保存済みの同じ重みを読みます。どちらも `iload_0 → iload_1 → iadd → ireturn` の4ステップです。`demo` の表示にはJavaの命令名、`fixed` の表示には変換後の命令名を使います。

[Arithmetic.java](../examples/arithmetic/Arithmetic.java) を変更したら `pixi run compile` で生成し直し、`pixi run -e jdk javap -c -classpath build/classes Arithmetic` で確認します。配布する命令を変更するときだけ、`javap` の出力を [Arithmetic.javap](../examples/arithmetic/Arithmetic.javap) に反映します。[テスト](../tests/test_classfile/reader.py)で3メソッドの命令、引数、バイト位置をクラスファイルと照合します。

## 固定した重みに命令列を渡す方式

```text
.class → classfile/reader.py → program.py → 命令のキーと値
                                          ↓
入力 → 状態 → 命令を選ぶ → 制御信号 → 履歴を読む → 状態更新 → 停止時に結果を返す
          ↑                                            │
          └────────────────────────────────────────────┘
```

[classfile/reader.py](../neuraljvm/classfile/reader.py) は対象メソッドから辿れる同じクラスの静的呼び出しを解決します。[program.py](../neuraljvm/program.py) が引数と戻り値、スタック上の型、各経路でのローカル変数の初期化を検査し、バイト位置を命令番号に直します。これは限定した形式の検査です。任意のクラスファイルの正当性を保証する機能はありません。

[fixed/decoder.py](../neuraljvm/fixed/decoder.py) の `make_decoder()` は命令列を引数に取りません。制御と状態更新を行う2組のReGLU層を、それぞれ3つの行列で表します。各層の出力は `(ReLU(x @ gate) * (x @ up)) @ down` です。

1. 状態の命令番号をクエリとしてハードアテンションで入力の1行を選びます。値には命令の種類と定数や移動先が入っています。
2. 制御層が分岐、32ビットの桁あふれ、停止、読み書きの位置を計算します。履歴の値と配列の長さは別々に検索します。
3. 更新層が次の命令番号、呼び出し深さ、スタック、変数、範囲外信号などを計算します。1ステップの状態は14要素です。
4. 履歴には更新前の状態を記録します。位置0は書き込みなし、1〜32はフレーム、33以降は配列ごとの長さと要素に割り当てます。同じ位置には最新の記録を使います。実行ごとに履歴を初期化します。

Python側は命令の整形、行列演算とAttention、履歴管理、実行回数と異常の監視、入出力を担います。命令名を見て処理を切り替える箇所は入力の作成と表示にあります。推論中の計算経路は全命令共通です。

## メソッドごとに専用の重みを作る方式

```text
examples/sum/Sum.java
   │ javac と javap -c
   ▼
neuraljvm/bytecode.py   命令の位置、名前、引数
   ▼
neuraljvm/specialized/compiler.py   各命令を行列の要素に変換
   ▼
neuraljvm/specialized/weights.py    重みの名前と保存形式
   ▼
neuraljvm/specialized/runtime.py    同じ計算を停止信号まで繰り返す
```

サンプル固有のクラス名、メソッド名、入力範囲、Javaとの照合は [examples/sum/](../examples/sum/) が持ちます。重みを読み込んだ後は、実行側でJavaの命令を判別する処理はありません。

### 命令と重み

[bytecode.py](../neuraljvm/bytecode.py) の `Instruction` は、バイト位置・命令名・整数の引数を持ちます。例えば `13: goto 2` の `2` は移動先のバイト位置です。命令は長さが異なるので、配列の添字とバイト位置を区別します。

[compiler.py](../neuraljvm/specialized/compiler.py) は状態の先頭8要素に定数、スタック上部の2値、2変数の書き込み先フラグ、書き込む値、読み出した値、停止信号を割り当てます。残りは命令ごとに1要素で、実行中の位置だけが1になります。`Sum.sum` は12命令なので状態は20次元です。

| 命令 | サンプル内での役割 |
| --- | --- |
| `iconst_0`, `istore_1` | 0を積む、合計をローカル変数1に保存する |
| `iload_0`, `iload_1` | 引数または合計の最新値を読む |
| `ifle`, `goto` | 0以下なら終了処理へ進む、ループの判定に戻る |
| `iadd`, `iinc` | 2値を足す、ローカル変数0を定数だけ増減する |
| `ireturn` | 結果と停止信号を出す |

この変換は、分岐先と `iinc` の時点でスタックが空になるサンプルを前提にしています。[verify.py](../neuraljvm/specialized/verify.py) が、命令の引数、変数の初期化、分岐先とスタックの制約を変換前に検査します。

### 重みの境界

[weights.py](../neuraljvm/specialized/weights.py) は、名前付きのNumPy配列を `.npz` に保存します。`Sum.sum` 専用の重みの形状は次のとおりです。

| 配列 | 形状 | 役割 |
| --- | --- | --- |
| `start`, `seed` | 各20 | 入力 n から初期状態を作る |
| `query`, `key` | 各20 × 2 | 読みたい変数と書き込み先を照合する |
| `value`, `output` | 各20 | 選んだ値を読み出し用の位置に移す |
| `gate`, `up`, `down` | 20 × 52、20 × 52、52 × 20 | ReGLU層で次の状態を計算する |
| `stop`, `result` | 各20 | 停止信号と返り値を読む |

[runtime.py](../neuraljvm/specialized/runtime.py) は1ヘッドのハードアテンションで、同点の候補から最新の書き込みを選びます。履歴は実行ごとに初期化します。全履歴を毎ステップ検索するので、ステップ数に対して検索の合計コストは二次的に増えます。

## 拡張するときの置き場所

| 変更 | 追加・編集する場所 | 確認すること |
| --- | --- | --- |
| 新しいJavaの例 | `examples/<名前>/` | Javaソース、実行方法、入力範囲、期待値を一緒に置く。既存の変換と実行を呼ぶ |
| 新しい命令 | 専用方式は `specialized/compiler.py` と `specialized/verify.py`、固定方式は `classfile/decoder.py`、`program.py`、`fixed/layout.py`、`fixed/decoder.py` | スタックの変化、分岐、境界値をJavaと照合する |
| 重みの形式変更 | `neuraljvm/specialized/weights.py` と `tests/` | 既存の配布用重みを読み込んで確認する。互換性を失う場合は形式の識別と移行方法を決める |
| 新しい計算方式の比較 | [ロードマップの子Issue](https://github.com/shunmoridev/NeuralJVM/issues/1) | 仮説、条件、実測、判断、未確認事項を分ける。再現用のコードはリポジトリに置く |
| 継続的に守る動作 | `tests/` | JDK不要のテストと、実際にJavaを使う照合を分ける |
| 仕様、入門教材 | `docs/`、`docs/tutorials/` | 実装と一緒に変更する説明と、実行して試せる例を置く |
| ローカルの生成物 | `build/` | 実験別に分け、Gitの対象外にする |

進捗、優先順位、未決事項はGitHub Issuesで管理します。[実験一覧](../experiments/)は入門の章と同じ順で、問い、入力、実測値、再現方法を示します。初期の比較記録のフォルダー名は、既存のIssueからのリンクを保つために残しています。

重みは原則として再生成します。配布する小さな見本だけを `.gitignore` で個別に許可し、対応するソースと照合テストを添えます。ビルド時の `.class`、仮想環境、計測ログはコミットしません。
