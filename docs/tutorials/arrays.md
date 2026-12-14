# 7　配列の読み書きで並べ替える

[目次](README.md) · [前へ　再帰](calls-and-arrays.md) · [次へ　発展・Attention](attention.md)

[ArrayOps.java](../../examples/fixed/ArrayOps.java) の `sort` は隣り合う数を比べます。左の方が大きいときは2つを交換して1つ戻り、それ以外は1つ進みます。

```sh
pixi run fixed ArrayOps.sort "[3,-2,3,1]"
```

```text
ArrayOps.sort = [-2, 1, 3, 3]  (206 steps)
```

交換は3回です。最後の1が左に移るたびに、同じ場所を何度も読み書きします。

```text
[3, -2, 3, 1] → [-2, 3, 3, 1] → [-2, 3, 1, 3] → [-2, 1, 3, 3]
```

## 交換した後で何が読めるか

配列を2要素に絞りましょう。`iaload` は要素を読み、`iastore` は要素に書き込みます。

```sh
pixi run fixed ArrayOps.sort "[3,1]" --trace
```

| ステップ | 命令 | 確かめること |
| ---: | --- | --- |
| 13、16 | `iaload` | 読み出した値が順に `top=3`、`top=1` になる |
| 29、35 | `iastore` | 右に3、左に1を書き込む |
| 56、59 | `iaload` | 同じ位置を読むと、今度は `top=1`、`top=3` になる |

NeuralJVMは入力配列をコピーし、先頭に長さ、その次から各要素を置きます。書き込みのたびに位置と値を履歴に追加します。読み出しでは、同じ位置を指す記録のうち**最新の値**を使います。交換後にもう一度比較すると、正しい順に並んでいることが分かります。

## 試してみる

配列を2つ渡すとどうなるでしょうか。`separate` は片方の先頭に7、もう片方の先頭に3を書き込み、先頭同士の差を返します。

```sh
pixi run fixed ArrayOps.separate "[0]" "[0]" --trace
```

<details>
<summary>2つの配列を見分ける方法</summary>

答えは4です。`locals=[33, 50, 0, 0]` の33と50がそれぞれの配列の開始位置です。どちらも添字は0ですが、別々の位置に書いているので、11ステップ目で7、14ステップ目で3を読み出せます。

</details>

## 配列の範囲を確かめる

各配列は最大16要素です。長さ2なら添字は0と1です。次の1行目は5を返し、2行目は意図的に範囲外を指定しています。

```sh
pixi run fixed ArrayOps.get "[8,5]" 1
pixi run fixed ArrayOps.get "[8,5]" 2
```

`Array index 2 outside length 2` が表示され、実行が止まります。Javaの例外を捕まえて処理を続ける機能はありません。

[7つの実験の結果を見比べる](../../experiments/) · [発展編へ　Attentionで命令を選ぶ →](attention.md)
