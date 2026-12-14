# 発展　自分で書いたメソッドを動かす

[目次](README.md) · [前へ　整数の桁あふれ](integers.md) · [次へ　実装の設計](../architecture.md)

初めての場合はリポジトリのルートで `pixi run compile` を実行しておきます。ここでは共通の重みを作った**後**に、別のプログラムを用意します。Javaの `main` メソッドは不要です。

## 自分のクラスを作る

リポジトリのルートにある `build` フォルダーに、次の内容を `MyMath.java` として保存します。

```java
public class MyMath {
    public static int plusSeven(int n) {
        return n + 7;
    }
}
```

OpenJDK 25のコンパイラでクラスファイルを作り、命令を表示します。

```sh
pixi run -e jdk javac --release 25 -d build/classes build/MyMath.java
pixi run -e jdk javap -c -classpath build/classes MyMath
```

`plusSeven` の下で、変数を読む `iload_0`、7を積む `bipush 7`、足す `iadd`、返す `ireturn` を探します。

## 重みをそのまま使う

```sh
pixi run fixed MyMath.plusSeven 10 --trace
```

`MyMath.plusSeven = 17  (4 steps)` が結果です。上の `javap` は人間が中を確認するためのもので、固定方式は [classfile/reader.py](../../neuraljvm/classfile/reader.py) で `build/classes/MyMath.class` のバイト列から対象メソッドを直接読み取ります。

読み取るときは、命令の位置に注意が必要です。今回の命令はバイト位置 0、1、3、4 に並びます。`bipush` と引数の7で2バイトを使うためです。実行用の表に並べると、命令の番号は 0、1、2、3 になります。分岐の移動先もこの番号に合わせます。

## 試してみる

7を9に変えて `javac` の行だけを再実行し、同じ `pixi run fixed MyMath.plusSeven 10` を実行してください。ここでは実験のためメソッド名は変えません。

<details>
<summary>何が変わったか</summary>

答えが19になります。変わったのは新しくコンパイルしたクラスの定数です。`build/decoder.npz` は同じファイルを使っています。

</details>

扱うのは引数と結果が `int` または `int[]` の静的メソッドの一部です。クラスの初期化処理、同名の静的メソッドのオーバーロード、例外ハンドラーなどは未対応です。実験には自分で作ったクラスを使ってください。

[Javaクラスファイル仕様のCode属性](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-4.html#jvms-4.7.3)
