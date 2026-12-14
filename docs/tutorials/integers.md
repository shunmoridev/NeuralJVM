# 発展　1を足すと負数になる境界

[目次](README.md) · [前へ　Attention](attention.md) · [次へ　自分のメソッド](class-files.md)

固定重み方式を使います。初めての場合はリポジトリのルートで `pixi run compile` を実行しておきます。

[Numbers.java](../../examples/fixed/Numbers.java) の `increment` は1を足すだけのメソッドです。Javaの `int` が表せる最大の数を渡してみます。

```sh
pixi run fixed Numbers.increment 2147483647
pixi run fixed Numbers.decrement -2147483648
```

| 式 | 普通に計算した値 | Javaのintでの結果 |
| --- | ---: | ---: |
| 2147483647 + 1 | 2147483648 | −2147483648 |
| −2147483648 − 1 | −2147483649 | 2147483647 |

Javaのintは32ビットです。2の32乗、すなわち4,294,967,296通りのパターンがあります。最大値からもう1つ進むと最小値になります。

## いつ値を直すのか

```java
n++;
if (n < 0) return n + 1;
return 0;
```

```sh
pixi run fixed Numbers.afterOverflow 2147483647 --trace
```

1. 最初の増加命令で変数0が −2,147,483,648 になります。
2. 次の判定では負数なので、さらに1を加える経路に進みます。
3. 答えは −2,147,483,647 です。表示直前まで正数のままにすると違う経路を通り、答えは0になってしまいます。

固定方式では、1つ目の全結合層が計算結果の上限超過・範囲内・下限超過をそれぞれ −1、0、1 で表します。2つ目の層がその値に2の32乗を掛けて足します。この方法は1回の加減算で高々1周しかしない範囲を利用しています。専用方式の計算にはこの補正がありません。

## 試してみる

[フィボナッチ数列](fibonacci.md)は0、1から始まり、直前の2つを足して進みます。最初の0を0番目とすると、何番目の返り値が初めて負数になるでしょうか。

```sh
pixi run fixed Numbers.fib 46
pixi run fixed Numbers.fib 47
```

<details>
<summary>答えと確かめ方</summary>

46番目は1,836,311,903、47番目は −1,323,752,223 です。数学上の47番目は2,971,215,073です。ここから4,294,967,296を引くと、Javaの答えに一致します。

</details>

[Java仮想マシンの加算命令の仕様](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-6.html#jvms-6.5.iadd)
