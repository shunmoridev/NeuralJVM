# Javaファイルだけでサンプルを追加する

[教材の目次](README.md) · [自分で書いたメソッドを動かす](class-files.md)

`examples/` の下に `.java` ファイルを置くと、`pixi run compile` がサブフォルダまで探してまとめてコンパイルします。Pythonの登録作業や `__init__.py` は不要です。リポジトリのルートから試してください。

`compile` と `build` は `javac --release 25` でコンパイルします。出力はJava 25のクラスファイル（69.0）です。プレビュー機能は使えません。

## 整数を4倍にする

`examples/custom/Quad.java` を作ります。今回は足し算を2回使います。

```java
public class Quad {
    public static int fourTimes(int n) {
        int twice = n + n;
        return twice + twice;
    }
}
```

```sh
pixi run compile
pixi run fixed Quad.fourTimes 7
```

`Quad.fourTimes = 28` とステップ数が表示されます。`compile` で作った `build/classes/Quad.class` と共通の重み `build/decoder.npz` を読み込んでいます。`return twice + n;` に書き換え、同じ2行を実行すると答えは21になります。

`package demo;` を書いた場合は `pixi run fixed demo.Quad.fourTimes 7` と指定します。パッケージのない同名クラスを別々のフォルダに置くと、まとめてコンパイルするときに名前が衝突します。

## メソッド専用の重みを作る

コードを4倍の計算に戻して実行します。

```sh
pixi run build examples/custom/Quad.java --bake fourTimes
pixi run method build/methods/Quad.fourTimes.npz 7
```

こちらも答えは28です。命令を組み込んだ重みを読み込むので、実行時に `.class` は使いません。Javaを変更したらもう一度 `--bake` で作り直します。

専用の重みにできるのは、[対応する9種類の命令](../../neuraljvm/specialized/verify.py)で表せる `static int メソッド名(int)` です。例えば `n * 4` で使う乗算命令には未対応です。コンパイルや変換に失敗したときは前回の生成物が残ります。成功を確認してから実行してください。

## ビルドする範囲を選ぶ

| 目的 | コマンド |
| --- | --- |
| 指定したファイルだけをコンパイルする | `pixi run build examples/custom/Quad.java` |
| フォルダ内のJavaと共通の重みをまとめて作る | `pixi run build examples/custom --decoder` |
| 複数のクラスから対象を選ぶ | `pixi run build examples --bake Quad.fourTimes` |
| 共通の重みだけを作る | `pixi run build --decoder` |

ファイルやフォルダは複数指定できます。出力先は `-d` で変更でき、既定は `build/` です。`--bake` でメソッド名が重なったときは、パッケージ名を含むクラス名で指定します。

## インストール済みのコマンドを使う

JDK 25の `javac` が使える環境では、[インストールしたコマンド](../../README.ja.md)からもビルドできます。

```sh
neuraljvm build examples/hello-world/HelloWorld.java
neuraljvm -cp build/classes HelloWorld
```

1行目でコンパイルし、2行目で `Hello, World!` と表示します。起動時に共通の重みをメモリ上で作るので、こちらは `--decoder` を省けます。対応する `main` の範囲は [HelloWorldの教材](hello-world.md) で解説しています。

## Javaとの照合

任意のソースをビルドするときは、サンプルの `main` は実行しません。引数なしの `pixi run build` は従来どおり合計の40件、`pixi run methods` は3メソッドの計3,039件をJavaと照合して専用の重みを保存します。
