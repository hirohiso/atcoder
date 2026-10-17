# ランダムテスト環境

`src/main/java/Main.java`（本命解）と `src/main/java/Naive.java`（愚直解）に
同じランダム入力を食わせて、出力が食い違うケースを探す。

## 構成

| ファイル | 役割 |
| --- | --- |
| `CHEATSHEET.md` | hypothesis の書き方・AtCoder 入力のレシピ集（**まずこれを読む**） |
| `generator.py` | 入力ケースの定義と hypothesis による生成（副作用なし・**問題ごとに書き換える**） |
| `main.py` | 生成した入力を `cases/` に連番ファイルで書き出す CLI |
| `runner.sh` | 入力生成 → `javac` → 両者を実行して `diff` |
| `tests/` | 生成ロジックの pytest |
| `cases/` | 生成された入力（git 管理外） |
| `failures/` | 不一致ケースの入力と両者の出力（git 管理外） |

## 使い方

```sh
cd random_testing
uv sync           # 初回のみ

./runner.sh                 # 100 ケース生成して比較（最初の不一致で停止）
./runner.sh -n 500          # ケース数を指定
./runner.sh --seed 42       # 生成を再現可能にする
./runner.sh --all           # 不一致があっても最後まで実行
./runner.sh --skip-gen      # cases/ の既存入力を使い回す（失敗を再現したいとき）
./runner.sh --timeout 5     # 1 実行あたりの制限秒数（既定 10 秒）
```

不一致が出ると入力と両者の出力を標準出力に表示し、`failures/` にも残す。
`failures/000012.in` を直接流し込んでデバッグできる。

```sh
java -cp ../out/production/classes Main < failures/000012.in
```

入力だけ作りたいときは `main.py` を直接叩く。

```sh
uv run main.py --count 50 --out-dir cases --seed 1
uv run main.py --help
```

## 問題を変えるとき

`generator.py` の以下 3 つだけを書き換える。

1. `Case` — 1 ケースの入力を表すデータ構造
2. `case_strategy()` — hypothesis の生成戦略（制約はここに書く）
3. `format_case()` — `Case` を実際の入力テキストへ整形

`Naive.java` が全探索なら計算量が爆発しないよう `Params.max_n` を小さく保つこと。
書き換えたら `uv run pytest` でテストも合わせて更新する。

戦略の書き方・木やグラフなど頻出入力のレシピは [CHEATSHEET.md](CHEATSHEET.md) にまとめてある。

## 補足

- コンパイル・実行は **JDK 24** を使う（`build.gradle` の toolchain と同じ）。
  `/usr/libexec/java_home -v 24` で解決し、見つからなければ黙って別バージョンを使わずエラーで止まる。
  変えたいときは `JAVA_VERSION=25 ./runner.sh`。
- `Naive.java` は `Main.java` 内の `FastScanner` を使うため、`runner.sh` は両方まとめてコンパイルする。
- 実行時に `ATCODER=1` を設定し、`Main` のデバッグ出力を抑制した上で標準エラーは破棄している。比較対象は標準出力のみ。
- 制限時間を有効にするには `timeout` 系コマンドが必要。macOS では `brew install coreutils`（`gtimeout` が使われる）。
