# NeuralJVM の7つの実験

[チュートリアル](../docs/tutorials/)と同じ順に、`add(3, 5)` から始めます。表の「命令数」はメソッドに含まれる命令の数、「ステップ」は実際に実行した回数です。1ステップでTransformerが1命令を実行します。

| 実験 | 確かめること | 入力 | 結果 | 命令数 | ステップ |
| ---: | --- | --- | --- | ---: | ---: |
| 001 | [スタックの上の2つを足す](../docs/tutorials/java-to-weights.md) | `add(3, 5)` | 8 | 4 | 4 |
| 002 | [引く順番を変える](../docs/tutorials/subtract.md) | `subtract(8, 3)` | 5 | 4 | 4 |
| 003 | [条件で次の命令を選ぶ](../docs/tutorials/branch.md) | `max(3, 5)` | 5 | 7 | 5 |
| 004 | [ループで1からnまで足す](../docs/tutorials/trace.md) | `sum(10)` | 55 | 12 | 86 |
| 005 | [複数の変数を更新する](../docs/tutorials/fibonacci.md) | `fib(10)` | 55 | 18 | 128 |
| 006 | [再帰で呼び出し元に戻る](../docs/tutorials/calls-and-arrays.md) | `sumRecursive(3)` | 6 | 11 | 31 |
| 007 | [配列の同じ場所に書いて読む](../docs/tutorials/arrays.md) | `sort([3, -2, 3, 1])` | `[-2, 1, 3, 3]` | 41 | 206 |

## 001〜003　命令と入力を一つずつ変える

リポジトリのルートで実行します。最初の3例は[配布した命令列](../examples/arithmetic/Arithmetic.javap)を使うため、Javaは不要です。

```sh
pixi run demo 3 5 --trace
pixi run demo --op subtract 8 3 --trace
pixi run demo --op max 3 5 --trace
```

- **001**　2番目の引数を9にすると、結果は12になる。実行する4命令は変わらない。
- **002**　引数を3、8の順にすると結果は −5 になる。`isub` がスタックの上から2番目の値から、一番上の値を引くため。
- **003**　引数が3、5なら `pc` は `0 → 1 → 2 → 5 → 6`、5、3なら `0 → 1 → 2 → 3 → 4` を通る。結果はどちらも5。

## 004〜007　同じ命令を何度も使う

`compile` はOpenJDK 25でサンプルをコンパイルし、共通の重みを `build/decoder.npz` に保存します。各 `fixed` コマンドに `--trace` を付けると途中の状態も見られます。

```sh
pixi run compile
pixi run fixed Sum.sum 10
pixi run fixed Numbers.fib 10
pixi run fixed Calls.sumRecursive 3
pixi run fixed ArrayOps.sort "[3,-2,3,1]"
```

- **004**　`sum(0)` はループに入らず6ステップ。`sum(3)` は3周で30ステップ。1周で8ステップ増える。
- **005**　`fib(10)` と `sum(10)` はどちらも `iadd` を10回実行して55を返す。`fib` では隣り合う2項を更新するため、ループの1周は12ステップになる。
- **006**　`sumRecursive(3)` は深さ3まで呼び出し、戻りながら3回足す。`sum(3)` と結果は同じ6だが、ループの30ステップに対して再帰は31ステップかかる。
- **007**　`[1, 3]` は書き込み0回、25ステップ。`[3, 1]` は書き込み2回、68ステップ。表の4要素の例では3回の交換で `iastore` を6回実行した。

## 実測条件と照合

Windows x64、Python 3.12.16、NumPy 2.5.5、OpenJDK 21.0.13.1。表はコンパイルした各メソッドを固定重み方式で実行した結果です。バイトコードはコンパイラやソースによって変わるため、命令数とステップ数も変わる場合があります。

```sh
pixi run fixed Arithmetic.add 3 5
pixi run fixed Arithmetic.subtract 8 3
pixi run fixed Arithmetic.max 3 5
pixi run test
```

最初の3つは `demo` と同じ入力を `.class` から実行します。[テスト](../tests/test_classfile.py)では、表の7例を順に実行し、答え、命令数、ステップ数を検査します。最初の3メソッドは配布した命令列とコンパイル結果の一致も確認し、負数、等値、32ビットの上下限を含む[10組](../tests/Oracle.java)を渡してJavaの結果と計30件照合します。

## 初期の実装と比較した記録

[開発時のIssue](https://github.com/shunmoridev/NeuralJVM/issues/1)からも読めるように、次の2件は当時のURLを保っています。フォルダー名の番号は実装した順です。

- [ループの減らし方を変えると専用の重みは何個変わるか](001-sum/)
- [3つのメソッドをそれぞれ専用の重みに変換する](002-methods/)
