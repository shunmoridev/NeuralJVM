# Javaの足し算をコードで追う

[Methods.java](../examples/methods/Methods.java) の `twice(int n)` は `return n + n;` を実行します。入力を10にして、どこで20になるか見てみましょう。コマンドはリポジトリのルートで実行します。

## 最初に読む3か所

```sh
pixi run compile
pixi run fixed Methods.twice 10 --trace
```

| ステップ | 表示される命令 | 計算用のスタック（右端が先頭） |
| --- | --- | --- |
| 1 | `load_0` | 10 |
| 2 | `load_0` | 10, 10 |
| 3 | `iadd` | 20 |
| 4 | `ireturn` | 20を返す |

1. **命令を読む**　[classfile/decoder.py](classfile/decoder.py) の `_PLAIN` を見ると、クラスファイルの1バイト `0x60` が `iadd` に対応しています。
2. **足し算の重みを作る**　[fixed/decoder.py](fixed/decoder.py) の `_update()` で `emit(TOP, op["iadd"]` を探します。スタック上の2値を足す計算を行列に組み込みます。`wrap` は32ビットの桁あふれを補正する値です。
3. **重みを使う**　[fixed/runtime.py](fixed/runtime.py) の `execute()` で `nxt = model.update(features)` を探します。3ステップ目にこの計算でスタックの先頭が20になります。

## 2つの方式の違い

固定方式では、命令列を実行時に読みます。共通の重みは別に作っておきます。

```text
Methods.class → classfile/ → program.py → 命令列 ────┐
                                                    ├→ fixed/runtime.py → 20
fixed/decoder.py → decoder.npz ─────────────────────┘
```

専用方式では、選んだメソッドの命令列を重みに組み込みます。同じ入力で試してみましょう。

```sh
pixi run build examples/methods/Methods.java --bake twice
pixi run method build/methods/Methods.twice.npz 10
```

こちらも20を4ステップで返します。[specialized/compiler.py](specialized/compiler.py) の `bake()` が命令ごとの行列を作り、[specialized/runtime.py](specialized/runtime.py) の `run()` が重みと入力値だけで計算します。専用方式では整数が桁あふれしないことを前提にしています。

## 調べたいことから探す

| 疑問 | ファイルと入口 |
| --- | --- |
| Javaファイルはどう集める？ | [build.py](build.py) の `java_sources()` と [jdk.py](jdk.py) の `compile_java()` |
| クラスからメソッドを探すには？ | [classfile/reader.py](classfile/reader.py) の `ClassFile.method()`。定数プールの読み方は [binary.py](classfile/binary.py) |
| どの型が使える？ | [program.py](program.py) の `Method.signature()` で引数と戻り値を判定し、`_check()` で命令ごとの型を検査 |
| スタックの位置や命令の一覧は？ | [fixed/layout.py](fixed/layout.py) の `TOP`、`LOCAL`、`OPS` |
| 専用方式で使える命令は？ | [specialized/verify.py](specialized/verify.py) の `SPECIALIZED` |
| HelloWorldの起動はどこから？ | [__main__.py](__main__.py) の `main()` から [classfile/reader.py](classfile/reader.py) の `load_main()` へ |

直下の `compiler.py`、`runtime.py`、`verify.py`、`weights.py` は既存のインポートを維持するための入口です。実装を読むときは [specialized/](specialized/) を開いてください。

[設計と制約](../docs/architecture.md) · [教材の目次](../docs/tutorials/) · [Javaサンプルの追加](../docs/tutorials/build.md)
