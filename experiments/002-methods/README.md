# 専用重みの比較記録　メソッドごとに専用の重みを作る

[入門実験002　引き算と値の順番](../../docs/tutorials/subtract.md) · [実験一覧](../)

[Issue #2](https://github.com/shunmoridev/NeuralJVM/issues/2) · [Javaソース](../../examples/methods/Methods.java) · [合計](../../examples/sum/Sum.java)

```sh
pixi run methods
pixi run method build/methods/twice.npz 10 -3
pixi run method build/methods/positive.npz 10 -3
pixi run method build/methods/sum.npz 10 -3
```

1つだけ作る場合は `pixi run methods twice` のように指定する。生成先は `build/methods/`。実行時にはJDKを使わない。

| メソッド | 命令数 | 状態の次元 | 入力10 | 入力−3 | Javaと一致した数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| twice | 4 | 12 | 20 | −6 | 1,013 / 1,013 |
| positive | 6 | 14 | 10 | 0 | 1,013 / 1,013 |
| sum | 12 | 20 | 55 | 0 | 1,013 / 1,013 |

Windows x64、OpenJDK 21、PixiのJDK環境で、−512から500までを各メソッドに渡して照合した。保存後に読み直した重みを使用した。合計用のファイルは配布版とSHA-256が一致した。

専用方式は2変数・2段のスタックと9種類の命令に限定する。未初期化変数、スタック不足や超過、分岐時に残る値、命令のない位置への移動は変換前に検出する。32ビットの桁あふれを含む計算はこの比較の範囲外。
