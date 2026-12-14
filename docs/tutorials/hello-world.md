# HelloWorldをクラス名で起動する

[教材の目次](README.md) · [Javaのソース](../../examples/hello-world/HelloWorld.java) · [比較テスト](../../tests/test_launcher.py)

この章では、同じ `HelloWorld.class` をOpenJDKとNeuralJVMの両方で起動します。コンパイルは1回です。

```java
public class HelloWorld {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
```

## 1　コマンドを準備する

リポジトリのルートで [uv](https://docs.astral.sh/uv/) を使ってインストールします。`neuraljvm` が使える環境ではこの操作を省略できます。

```sh
uv tool install --python 3.12 .
```

シェルがコマンドを見つけられない場合は `uv tool dir --bin` の出力先がPATHにあるか確認します。Pythonの仮想環境で `python -m pip install .` を実行する方法もあります。

## 2　同じクラスファイルを2回使う

[Pixi](https://pixi.prefix.dev/latest/installation/) のJDK環境を使うと、OpenJDK 25をPC全体にインストールせずに試せます。`-d .` は現在のフォルダーにクラスファイルを作る指定です。

```sh
pixi run -e jdk javac --release 25 -d . examples/hello-world/HelloWorld.java
pixi run -e jdk java HelloWorld
neuraljvm HelloWorld
```

最後の2行は、それぞれ次の1行を表示します。

```text
Hello, World!
```

コマンドをインストールせずに試す場合は、最後の1行を `pixi run neuraljvm HelloWorld` に替えます。こちらはPythonとNumPyの環境で動きます。NeuralJVMの実行時には、JDKも `.java` ファイルも使いません。

JDK 25がすでにPATHにある場合は、サンプルのディレクトリでも試せます。

```sh
cd examples/hello-world
javac --release 25 HelloWorld.java
java HelloWorld
neuraljvm HelloWorld
```

別の場所から起動するときは `neuraljvm -cp examples/hello-world HelloWorld` のように、クラスのあるディレクトリを1つ指定します。引数はファイル名ではなくクラス名なので、末尾の `.class` は付けません。

## 3　どこで文字が出たのか

リポジトリのルートで次のコマンドを使い、`main` の下に並ぶ4命令を見つけてください。

```sh
pixi run -e jdk javap -c HelloWorld
```

| 命令 | 起きること | 操作後のスタック（右が上） |
| --- | --- | --- |
| `getstatic` | 出力先の `System.out` を積む | [出力先] |
| `ldc` | 文字列の番号を積む | [出力先, 文字列の番号] |
| `invokevirtual` | `println(String)` を呼ぶ。出力信号に文字列の番号が入る | [] |
| `return` | 値を返さずに終了する | [] |

クラスファイルには、文字列やメソッドの名前を収めた「定数プール」という表があります。番号は1から始まり、クラスごとに変わります。表示する文を重みに書き込む必要はありません。

1. [クラスの読み取り](../../neuraljvm/classfile/reader.py) が名前、`public static void main(String[])`、フィールドとメソッドの参照先を検査します。
2. [命令の変換](../../neuraljvm/program.py) がクラス内の文字列を番号と対応づけ、命令を入力用の数値にします。スタック上の型もここで検査します。
3. [固定デコーダー](../../neuraljvm/fixed/decoder.py) が命令を選びます。制御層で `println` の成分とスタック先頭の値を掛けると、出力するステップにだけ正の番号が出ます。0は出力なしです。更新層は呼び出しに使った2つの値をスタックから取り除きます。
4. [起動コマンド](../../neuraljvm/__main__.py) が受け取った文字列を標準出力へ書き、行末を付けます。文字列の内容はクラスファイルに、いつ出力するかは実行中の状態と命令に由来します。

`System.out` と `PrintStream.println(String)` は専用の入出力処理で扱います。Java標準ライブラリの内部や任意のオブジェクトを実行する機能はありません。

## 試してみる

`HelloWorld.java` を別の場所にコピーし、`println` を次の3行に置き換えてください。コンパイルし直したディレクトリで同じ起動コマンドを実行します。

```java
System.out.println("first");
if (args.length > 0) System.out.println("skipped");
System.out.println("last");
```

<details>
<summary>どの文字列が表示されるか</summary>

`first` と `last` の2行です。この起動方法では引数の配列が空なので、途中の出力命令は実行されません。`skipped` はクラスファイルに含まれていても表示されません。

</details>

## 対応範囲

- クラス自身が宣言した `private` 以外の `static void main(String[])` と `static void main()` を起動できます。[Java 25の起動規則](https://docs.oracle.com/javase/specs/jls/se25/html/jls-12.html#jls-12.1.4) に従い、両方あれば `String[]` 付きが優先されます。この場合は空の配列を渡します。
- インスタンスを作る必要がある `void main()` には未対応です。上の例では `public static void main(String[] args)` を `static void main()` に書き換えて試せます。
- `-cp` はディレクトリ1つです。アプリ引数、JAR、文字列連結、`println(int)`、`System.err`、任意の標準ライブラリ呼び出しには未対応です。
- 失敗時は標準エラーと終了コードで知らせます。未対応の命令や参照は実行前に検査します。対象は自分で用意した信頼できるクラスです。
- このコマンドでは固定重みを起動時に組み立てます。従来の数値計算用 `decoder.npz` は引き続き数値メソッド用に使えます。

[起動の仕様](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html) · [クラスファイルの仕様](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-4.html) · [実験の記録](https://github.com/shunmoridev/NeuralJVM/issues/12)
