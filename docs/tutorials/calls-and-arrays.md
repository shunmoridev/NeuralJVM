# 6　再帰で呼び出し元に戻る

[目次](README.md) · [前へ　複数の変数](fibonacci.md) · [次へ　配列](arrays.md)

[ループの章](trace.md)と同じ `3 + 2 + 1` を、今度はメソッドが自分自身を呼び出す**再帰**で計算します。[Calls.java](../../examples/fixed/Calls.java) を見てみましょう。

```java
public static int sumRecursive(int n) {
    if (n <= 0) return 0;
    return n + sumRecursive(n - 1);
}
```

最初の呼び出しでは、3に足す値がまだ分かりません。`sumRecursive(2)` の結果を待つ間、3を覚えておく必要があります。

```sh
pixi run fixed Calls.sumRecursive 3 --trace
```

```text
sumRecursive(3) = 3 + sumRecursive(2)            → 3 + 3 = 6
    sumRecursive(2) = 2 + sumRecursive(1)        → 2 + 1 = 3
        sumRecursive(1) = 1 + sumRecursive(0)    → 1 + 0 = 1
            sumRecursive(0) = 0
```

## どの足し算に戻るか

`depth` は命令を実行する直前の呼び出しの深さです。`invokestatic` で1つ深くなり、`ireturn` で1つ戻ります。深さ0での `ireturn` で実行が終わります。

| ステップ | depth | 命令 | 出来事 |
| ---: | ---: | --- | --- |
| 7 | 0 | `invokestatic` | 3を残し、引数2で呼び出す |
| 14 | 1 | `invokestatic` | 2を残し、引数1で呼び出す |
| 21 | 2 | `invokestatic` | 1を残し、引数0で呼び出す |
| 25 | 3 | `ireturn` | 0を返す |
| 26 | 2 | `iadd` | 1 + 0 = 1 |
| 28 | 1 | `iadd` | 2 + 1 = 3 |
| 30 | 0 | `iadd` | 3 + 3 = 6 |
| 31 | 0 | `ireturn` | 最後の答え6を返す |

3回の `iadd` はどれも `pc=9` です。足す数が違うのは、呼び出しごとに命令の位置、ローカル変数、スタックをひとまとめにして履歴に残すためです。これを**フレーム**と呼びます。

戻るときは深さを手掛かりに最新のフレームを取り出し、引数の位置に返り値を載せます。例えば29ステップ目で一番外側に戻ると、スタックには最初に残した3と、返ってきた3が並びます。次の `iadd` でようやくこの2つを足せます。

## 試してみる

引数を2にすると、最大の深さと `iadd` の回数はどう変わるでしょうか。

```sh
pixi run fixed Calls.sumRecursive 2 --trace
```

<details>
<summary>答えを見る</summary>

最大の深さは2で、`iadd` は19、21ステップ目の2回です。22ステップ目で3を返します。

</details>

この実装では呼び出しの深さは32までです。実行ステップ数の上限は標準で8,192です。`--budget 10` を付けると、10ステップで答えが出ない計算を途中で止められます。
