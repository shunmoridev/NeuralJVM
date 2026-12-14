# 1　スタックに積んだ2つの数を足す

[目次](README.md) · [次へ　引き算と値の順番](subtract.md)

`add(3, 5)` の答えは8です。では、足し算が1回なのに、なぜ実行に4ステップかかるのでしょうか。

リポジトリのルートで次のコマンドを実行してください。[Pixi](https://pixi.prefix.dev/latest/installation/) が初回にPythonとNumPyを用意します。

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

## 1行のJavaが4命令になる

[Arithmetic.java](../../examples/arithmetic/Arithmetic.java) の最初のメソッドを見てみましょう。`a` に3、`b` に5が入ります。

```java
public static int add(int a, int b) {
    return a + b;
}
```

Javaのコンパイラはこの式を、短い命令の列に変換します。これが**バイトコード**です。NeuralJVMではTransformerを1回通るごとに、1命令ずつ進みます。

計算の途中で値を積んでおく場所が**スタック**です。下の表では右端が一番上です。実行ログの `top` にはこの位置の数だけが表示されます。

| ステップ | 命令 | 何が起きたか | スタックの変化 |
| ---: | --- | --- | --- |
| 1 | `iload_0` | 1つ目の引数を積む | `[] → [3]` |
| 2 | `iload_1` | 2つ目の引数を積む | `[3] → [3, 5]` |
| 3 | `iadd` | 2つ取り出し、和を積む | `[3, 5] → [8]` |
| 4 | `ireturn` | 一番上の8を返す | 実行終了 |

2行目で `top=5` になっても、3はその下に残っています。3行目で初めて3と5を一緒に使います。左端は実行回数、`pc` は実行した命令の番号です。命令番号は0から始まります。

## Transformerには何を渡したのか

```text
Javaから取り出した命令列    iload_0  iload_1  iadd  ireturn
入力する値                 3 と 5
```

`demo` は[配布している命令列](../../examples/arithmetic/Arithmetic.javap)を読みます。手元にJavaがなくても動くのは、あらかじめOpenJDKでこの命令列を取り出してあるためです。`Arithmetic.java` を編集しても `demo` の命令は変わりません。編集したソースを動かす方法は[発展編](class-files.md)で扱います。

Transformerの重みは、命令に応じて値をどう動かすかを表す数値の表です。今回の `iadd` では、スタックの上の2つにそれぞれ1を掛けて足した値を、次の状態に残します。重みは[固定の規則](../../neuraljvm/fixed/decoder.py)から組み立てます。答えを学習する工程はありません。

## 試してみる

2つ目の引数を変えてみましょう。どの行から表示が変わるでしょうか。

```sh
pixi run demo 3 9 --trace
```

<details>
<summary>答えを見る</summary>

2行目からです。`top` は `3 → 9 → 12 → 12` と変わります。命令は同じ4つです。

</details>

<details>
<summary>Javaに直接 return 3 + 5; と書くとどうなる？</summary>

OpenJDK 25で試すと、`bipush 8` と `ireturn` の2命令になりました。コンパイル時に8が求まるためです。引数で値を渡せば、実行中に `iadd` が働くところを観察できます。

</details>

[次へ　引き算で値の順番を確かめる →](subtract.md)
