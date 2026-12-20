# ランダムテスト環境

`src/main/java/Main.java`（本命解）と `src/main/java/Naive.java`（愚直解）に
同じランダム入力を食わせて、出力が食い違うケースを探す。

## 使い方

```sh
cd random_testing
uv sync           # 初回のみ

./runner.sh --help          # 今の問題で使える引数と既定値を確認
./runner.sh --preview -n 3 --max-n 4 --max-a 10 --seed 42
./runner.sh -n 100 --max-n 4 --max-a 10 --seed 42
```

`--preview` は入力を画面に表示する。Java のコンパイルや実行は行わず、
`cases/` と `failures/` も変更しない。
シードを省略しても生成時に値が表示される。同じ入力を再生成するには
件数と生成条件をそろえ、表示された値を `--seed` に渡す。

```sh
./runner.sh                 # 100 ケース生成して比較（最初の不一致で停止）
./runner.sh -n 500          # ケース数を指定
./runner.sh --all           # 不一致があっても最後まで実行
./runner.sh --skip-gen      # cases/ の既存入力を使い回す（生成条件は指定しない）
./runner.sh --timeout 5     # 1 実行あたりの制限秒数（既定 10 秒）
```

不一致が出ると入力と両者の出力を標準出力に表示し、`failures/` にも残す。
`failures/000012.in` を直接流し込んでデバッグできる。

```sh
java -cp ../out/production/classes Main < failures/000012.in
```

入力だけ作りたいときは `main.py` を直接叩く。

```sh
uv run main.py --count 50 --out-dir cases --seed 1 --max-a 20
uv run main.py --keep -n 5 --max-n 1
uv run main.py --help
```

通常は `000001.txt` などの連番ファイルを入れ替える。`--keep` は最大の番号の続きに追記する。
`runner.sh` は手書きのファイルも含めて `cases/*.txt` をすべて比較する。
生成範囲が狭い場合も指定件数を生成するため、同じ入力が複数回出ることがある。

## 問題を変えるとき

入力生成側で編集するのは [generator.py](generator.py) の冒頭だけ。

1. `Params` に生成条件と既定値を書く。必要に応じて `__post_init__` で値を検証する。
2. `Case` に 1 ケース分のデータを定義する。
3. `case_strategy()` で `params` を使って制約を満たす入力を組み立てる。
4. `format_case()` で入力を末尾改行付きの文字列にする。

`Params` の変更は `main.py` と `runner.sh` の引数・ヘルプに自動で反映される。
たとえば文字列問題に切り替えるときは次のように定義する。

```python
@dataclass(frozen=True)
class Params:
    max_len: int = 8
    alphabet: str = "abc"
    upper: bool = False

Case = str

@st.composite
def case_strategy(draw, params: Params = Params()) -> Case:
    word = draw(st.text(params.alphabet, min_size=1, max_size=params.max_len))
    return word.upper() if params.upper else word

def format_case(case: Case) -> str:
    return case + "\n"
```

```sh
./runner.sh --preview -n 5 --max-len 4 --alphabet xy --upper
uv run pytest -q
```

- 既定値が `int`、`float`、`str`、`bool` のフィールドを引数にする。`upper` は `--upper` と `--no-upper` で切り替える。
- タプルなど他の型は Python 側の設定を使う。設定が不要なら `class Params:` の中身を `pass` にする。
- 他の引数と同名の設定や `no_` で始まる真偽値には `param-` が付く。たとえば `--count 20 --param-count 3` なら、`params.count` を 3 にして 20 件生成する。
- ヘルプに説明を付けたいときは `dataclasses.field(default=8, metadata={"help": "文字列の最大長"})` を使う。

戦略の書き方・木やグラフなど頻出入力のレシピは [CHEATSHEET.md](CHEATSHEET.md) にまとめてある。

## 補足

- コンパイル・実行は **JDK 24** を使う（`build.gradle` の toolchain と同じ）。
  `/usr/libexec/java_home -v 24` で解決し、見つからなければ黙って別バージョンを使わずエラーで止まる。
  変えたいときは `JAVA_VERSION=25 ./runner.sh`。
- `Naive.java` は `Main.java` 内の `FastScanner` を使うため、`runner.sh` は両方まとめてコンパイルする。
- 実行時に `ATCODER=1` を設定し、`Main` のデバッグ出力を抑制した上で標準エラーは破棄している。比較対象は標準出力のみ。
- 制限時間を有効にするには `timeout` 系コマンドが必要。macOS では `brew install coreutils`（`gtimeout` が使われる）。
