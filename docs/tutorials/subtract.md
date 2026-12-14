# 2　引き算で値の順番を確かめる

[目次](README.md) · [前へ　足し算](java-to-weights.md) · [次へ　条件分岐](branch.md)

スタックに8、3の順に積むと、一番上には3があります。引き算をすると `8 − 3` と `3 − 8` のどちらになるでしょうか。

```sh
pixi run demo 8 3 --trace
pixi run demo --op subtract 8 3 --trace
```

`--op` で[実行するメソッド](../../examples/arithmetic/Arithmetic.java)を選びます。省略すると `add` です。同じ引数を渡して、2つのログを横に並べてみます。

| pc | `add(8, 3)` | スタック | `subtract(8, 3)` | スタック |
| ---: | --- | --- | --- | --- |
| 0 | `iload_0` | `[8]` | `iload_0` | `[8]` |
| 1 | `iload_1` | `[8, 3]` | `iload_1` | `[8, 3]` |
| 2 | **`iadd`** | `[11]` | **`isub`** | `[5]` |
| 3 | `ireturn` | 11を返す | `ireturn` | 5を返す |

変わった命令は `pc=2` の1つです。`isub` は一番上の3を取り出し、次に取り出した8から引きます。Javaの式と同じ順番になります。

```java
public static int subtract(int a, int b) {
    return a - b;
}
```

計算に使う重みはどちらも同じです。今回のように[桁あふれ](integers.md)が起きない範囲では、`iadd` は両方の値に1を掛け、`isub` は上の値に −1、その下の値に1を掛けて足します。どちらの計算結果を残すかは、入力した命令で決まります。

## 試してみる

今度は命令をそのままにして、引数の順番だけを変えます。

```sh
pixi run demo --op subtract 3 8 --trace
```

<details>
<summary>答えを見る</summary>

`[3, 8]` から `3 − 8` を計算するので、3ステップ目は `top=-5` です。4ステップ目で −5 を返します。

</details>

[次へ　条件によって次の命令を選ぶ →](branch.md)
