# 3　条件によって次の命令を選ぶ

[目次](README.md) · [前へ　引き算](subtract.md) · [次へ　ループ](trace.md)

2つの数のうち、大きい方を返す [`max`](../../examples/arithmetic/Arithmetic.java) を動かします。`max(3, 5)` と `max(5, 3)` はどちらも答えが5です。命令も同じ順番で進むでしょうか。

```java
public static int max(int a, int b) {
    if (a > b) return a;
    return b;
}
```

```sh
pixi run demo --op max 3 5 --trace
pixi run demo --op max 5 3 --trace
```

## 比較した直後の `pc` に注目する

| ステップ | `max(3, 5)` | `max(5, 3)` |
| ---: | --- | --- |
| 1 | `pc=0  iload_0` で3を積む | `pc=0  iload_0` で5を積む |
| 2 | `pc=1  iload_1` で5を積む | `pc=1  iload_1` で3を積む |
| 3 | `pc=2  if_icmple` で比較 | `pc=2  if_icmple` で比較 |
| 4 | **`pc=5`** で `b` を積む | **`pc=3`** で `a` を積む |
| 5 | `pc=6  ireturn` で5を返す | `pc=4  ireturn` で5を返す |

`if_icmple` は、先に積んだ値が後から積んだ値以下なら、指定された命令へ飛びます。`3 ≤ 5` なら `return a;` を飛ばして `return b;` へ進みます。`5 ≤ 3` は成り立たないので、すぐ次の `return a;` に進みます。

比較にはスタック上の2つの値を使い、両方とも取り出します。このとき表示される `top=0` は空になった枠の値です。引数は変数に残っているので、次に `iload_0` または `iload_1` で読み直せます。

<details>
<summary>配布した命令列には「if_icmple 7」とあるのに、なぜ pc=5 に飛ぶのか</summary>

[`javap` の出力](../../examples/arithmetic/Arithmetic.javap)の7はバイト位置です。比較命令は3バイトあるため、命令はバイト位置 `0, 1, 2, 5, 6, 7, 8` に並びます。NeuralJVMはこれに `0, 1, 2, 3, 4, 5, 6` と番号を振ります。バイト位置7にある命令が `pc=5` です。

</details>

## 試してみる

```sh
pixi run demo --op max 5 5 --trace
```

<details>
<summary>同じ数ならどちらを返す？</summary>

`5 ≤ 5` が成り立つので、4ステップ目は `pc=5  iload_1` です。2つ目の引数を返したことが、実行履歴から分かります。

</details>

[次へ　ループで1からnまで足す →](trace.md)
