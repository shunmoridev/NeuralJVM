# NeuralJVM 入門

Javaで書いた `return n + n;` は、どうやってTransformerの掛け算と足し算になるのでしょうか。この教材では、入力を変えながら実行結果と計算の途中を確かめます。

**最初の1分**　[Pixi](https://pixi.prefix.dev/latest/installation/) を用意し、リポジトリのルートで実行してください。

```sh
pixi run demo 3
```

`sum(3) = 6  (30 steps)` と表示されれば準備完了です。最初の例は学習済みモデル、GPU、Javaのインストールがなくても動きます。

## 読む順番

| 章 | 試すこと | 読み終えると説明できること |
| --- | --- | --- |
| [1　Javaと重み](java-to-weights.md) | 10を2倍にする | どこまでがOpenJDKで、どこからがNeuralJVMか |
| [2　ループを追う](trace.md) | 3 + 2 + 1 を30ステップで追う | 変数、スタック、命令の位置の違い |
| [3　同じ重みで違う計算](attention.md) | 入力10で20、10、55を出す | Attentionが次に読む命令を選ぶ仕組み |
| [4　整数の桁あふれ](integers.md) | 1を足して負数になる境界を試す | 計算途中の符号が次の分岐を変える理由 |
| [5　自分のメソッドを動かす](class-files.md) | 自分で書いた `plusSeven` を実行する | クラスファイルを入力にする利点と制約 |
| [6　再帰と配列](calls-and-arrays.md) | 呼び出し元に戻る、配列を並べ替える | 同じ場所に何度も書いた値をどう区別するか |

第2章からは一度 `pixi run compile` を実行します。初回にPixiがプロジェクト用のOpenJDK 21を用意します。各ページのコマンドは同じルートから実行してください。配布用の見本は変更しません。

### Javaのサンプルを追加する

[Javaファイルだけでサンプルを追加する](build.md) では、整数を4倍にするクラスを作り、共通の重みとメソッド専用の重みで同じ答えが出ることを確かめます。

### クラス名から実行する

[HelloWorldを起動する](hello-world.md) では、同じクラスファイルを `java HelloWorld` と `neuraljvm HelloWorld` で動かし、出力が起きるまでの4命令を追います。

### つまずいたら

- `pixi` が見つからない場合はインストール後にターミナルを開き直します。手元のPythonを使う場合は[セットアップ手順](../../README.ja.md#手元のpython環境を使う)もあります。
- `decoder.npz` や `.class` が見つからない場合は `pixi run compile` で作ります。`pixi run build` は合計専用の重みを作る別の操作です。
- `No halt` は指定回数までに終了信号が出なかったという意味です。数値を小さくし、`--trace` を付けてループの様子を確認します。

[設計を読む](../architecture.md) · [GitHubのロードマップ](https://github.com/shunmoridev/NeuralJVM/issues/1) · [日本語トップ](../../README.ja.md)
