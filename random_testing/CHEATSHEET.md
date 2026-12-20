# hypothesis チートシート（AtCoder ランダムテスト用）

`generator.py` を書き換えるときの手引き。
対象は Hypothesis 6.165.9 / Python 3.12。

---

## 0. 全体像：hypothesis をどう使っているか

hypothesis は本来「性質を満たさない反例を探す」ライブラリだが、
ここでは **入力生成器としてだけ** 使っている。

```
case_strategy()  ── hypothesis が値を作る設計図（＝戦略, SearchStrategy）
      ↓ generate_cases() が 100 回引く
Case, Case, Case, ...
      ↓ format_case() で文字列化
cases/000001.txt ...
      ↓ runner.sh
Main と Naive の出力を diff
```

書き換えるのは `generator.py` の冒頭。別の問題に切り替える例は [README](README.md#問題を変えるとき) を参照。

| 書き換える場所 | 何を書くか |
| --- | --- |
| `Params` | 生成条件と既定値。`max_n: int = 8` と書けば `./runner.sh --max-n 4` で変更できる |
| `Case` | 1 ケースの型。複数の値を持つなら `dataclass` が便利 |
| `case_strategy()` | 入力の制約（`1 <= K <= N` など）をコードで表現 |
| `format_case()` | `Case` → 実際の入力テキスト |

---

## 1. 最重要：`@st.composite` が基本形

**「値 A を引いて、その A に依存する値 B を引く」** という書き方さえ覚えれば
AtCoder の入力はほぼ全部書ける。`draw()` は「この戦略から 1 個引く」の意味。

```python
@st.composite
def case_strategy(draw, params: Params = Params()) -> Case:
    n = draw(st.integers(min_value=1, max_value=params.max_n))
    k = draw(st.integers(1, n * (n + 1) // 2))  # 区間の個数が上限
    a = draw(st.lists(st.integers(1, params.max_a), min_size=n, max_size=n))
    return Case(n=n, k=k, a=tuple(a))
```

ポイント:

- `draw()` の中身は **普通の Python**。`for` も `if` も使える。
- 制約は `filter` で弾くのではなく、**構成的に満たす**（`st.integers(1, n)` のように上限へ n を渡す）。
- 戻り値は `Case`。`list` は毎回新しく作られるので `tuple` にしておくと `frozen=True` と相性が良い。

呼ぶときは `case_strategy(params)` のように **関数として呼ぶ**（`draw` は自動で渡される）。

---

## 2. 戦略カタログ

### 数値

```python
st.integers(1, 10**9)          # 1 <= x <= 10**9
st.integers(min_value=0)       # 上限なし（AtCoder では上限を必ず付ける）
st.booleans()
st.sampled_from([2, 3, 5, 7])  # この中から 1 つ
st.sampled_from("RGB")         # 文字 1 つ
st.just(5)                     # 常に 5（固定値を混ぜたいとき）
st.integers(0, 3) | st.just(10**9)   # どちらか（境界値を意図的に混ぜる）
```

### 配列

```python
st.lists(st.integers(1, 50), min_size=n, max_size=n)              # 長さ n
st.lists(st.integers(1, 50), min_size=n, max_size=n, unique=True) # 相異なる
st.lists(...).map(sorted)                                          # 単調非減少
st.lists(..., unique=True).map(sorted)                             # 狭義単調増加
st.permutations(range(1, n + 1))                                   # 順列
st.lists(st.sampled_from(range(n)), unique=True, max_size=k)       # 部分集合
```

### 文字列

```python
st.text(alphabet="abc", min_size=1, max_size=10)   # 'abc' からなる文字列
st.text(alphabet="01", min_size=n, max_size=n)     # 長さちょうど n
st.integers(1, 10**9).map(str)                     # 先行 0 なしの数字列
```

> ⚠️ **`alphabet` を省略すると Unicode 全域**が出る（実測: ASCII は 2 割程度、
> `'ö M\U000eaacd'` のような文字列が普通に出る）。AtCoder 用途では必ず指定する。

### 組み立て

```python
st.tuples(st.integers(0, 9), st.text("ab", max_size=2))   # 固定長タプル
st.builds(Case, n=st.just(1), k=st.just(1), a=st.tuples(st.integers(1, 5)))
st.fixed_dictionaries({"n": st.integers(1, 5)})           # dict
```

### 変換・絞り込み

```python
strategy.map(f)          # 生成後に f を適用（安全・高速）
strategy.filter(pred)    # pred を満たすまで引き直す（遅い・多用禁止）
strategy.flatmap(f)      # 生成値から次の戦略を作る（composite で書く方が読みやすい）
```

---

## 3. AtCoder 頻出レシピ集

`@st.composite` の中に貼り、各例で使う上限を `Params` に定義する。
たとえばグリッドなら `max_h: int = 5` と `max_w: int = 5` を追加する。

### 1 <= K <= N

```python
n = draw(st.integers(1, params.max_n))
k = draw(st.integers(1, n))
```

### 長さ N の配列

```python
n = draw(st.integers(1, params.max_n))
a = draw(st.lists(st.integers(1, params.max_a), min_size=n, max_size=n))
```

### 順列 P（1..N の並べ替え）

```python
p = draw(st.permutations(range(1, n + 1)))
```

### 合計がちょうど S の非負配列（仕切り棒）

```python
cuts = sorted(draw(st.lists(st.integers(0, s), min_size=n - 1, max_size=n - 1)))
bounds = [0, *cuts, s]
a = [b - a_ for a_, b in zip(bounds, bounds[1:])]   # sum(a) == s
```

### 木（親配列で作れば必ず木になる）

```python
n = draw(st.integers(2, params.max_n))
# 頂点 i+1 の親を 1..i から選ぶ ⇒ 閉路ができない
edges = [(draw(st.integers(1, i)), i + 1) for i in range(1, n)]
```

### 連結な単純グラフ（木 ＋ 追加辺）

```python
n = draw(st.integers(2, params.max_n))
edges = {(draw(st.integers(1, i)), i + 1) for i in range(1, n)}   # まず全域木
pairs = [(a, b) for a in range(1, n + 1) for b in range(a + 1, n + 1)]
edges |= set(draw(st.lists(st.sampled_from(pairs), unique=True)))  # 辺を足す
edges = sorted(edges)   # 自己ループなし・多重辺なし・連結が保証される
```

### グリッド H×W

```python
h = draw(st.integers(1, params.max_h))
w = draw(st.integers(1, params.max_w))
grid = draw(st.lists(st.text(".#", min_size=w, max_size=w), min_size=h, max_size=h))
```

### 区間クエリ 1 <= L <= R <= N

```python
q = draw(st.integers(1, params.max_q))
queries = []
for _ in range(q):
    l = draw(st.integers(1, n))
    r = draw(st.integers(l, n))   # ← l に依存させれば L <= R が自動で成立
    queries.append((l, r))
```

### 相異なる座標

```python
pts = draw(st.lists(st.tuples(st.integers(0, 20), st.integers(0, 20)),
                    min_size=n, max_size=n, unique=True))
```

---

## 4. `format_case()` の書き方

出力は AtCoder の入力形式そのまま。改行と空白を間違えやすいので、
行のリストを作って最後に `"\n".join(...) + "\n"` するのが安全。

```python
def format_case(case: Case) -> str:
    lines = [
        f"{case.n} {case.k}",
        " ".join(map(str, case.a)),          # 1 行に空白区切り
        *[f"{u} {v}" for u, v in case.edges],  # 複数行
        *case.grid,                            # 文字列のリストはそのまま展開
    ]
    return "\n".join(lines) + "\n"
```

---

## 5. hypothesis の挙動で必ず知っておくこと

実測値付き。ここを知らないとハマる。

### ① 指定件数と異なる入力の数

Hypothesis の `max_examples` は生成件数の上限。探索空間が狭いと 1 回で作れる件数が少なくなる。

```
integers(1, 100)   max_examples=1000 →  100 件（空間が 100 通りしかない）
integers(1, 10**9) max_examples=1000 → 1000 件
lists(0..1, 長さ3) max_examples=100  →    8 件（空間が 2^3）
```

`generate_cases` は不足分を繰り返し生成するため、重複があり得る。
今の配列問題で次を実行すると、3 件とも同じ入力になる。

```sh
./runner.sh --preview -n 3 --max-n 1 --max-a 1
```

### ② サイズは最大値寄りに偏る

`st.lists(..., max_size=10)` を 1000 件引いたときのサイズ分布:

```
size=10 が 322 件（最頻）、size=0 は 1 件
```

大きいケースは自然に出るが、**空・最小ケースは意図的に混ぜないと出にくい**。

### ③ 境界値は自動では厚くならない

生成フェーズだけを回している都合上、`integers(1, 100)` の分布はほぼ一様
（1 か 100 が出る割合は実測 2.0% ＝ 一様と同じ）。
「最小値・最大値を厚めに」したいなら自分で混ぜる。

```python
n = draw(st.integers(1, params.max_n) | st.just(1) | st.just(params.max_n))
```

### ④ `filter` は生成効率を落とす

```
素の integers(1,1000)                  max_examples=300 → 300 件
.filter(lambda x: x % 100 == 0)        max_examples=300 → 116 件
```

条件が厳しいと `Unsatisfiable` で落ちる。**構成的に作れるならそちらを選ぶ。**

| やりたいこと | ✗ filter | ✓ 構成的 |
| --- | --- | --- |
| `l <= r` | `.filter(lambda t: t[0] <= t[1])` | `r = draw(st.integers(l, n))` |
| 偶数 | `.filter(lambda x: x % 2 == 0)` | `st.integers(0, 50).map(lambda x: x * 2)` |
| 相異なる | `.filter(lambda a: len(set(a)) == len(a))` | `st.lists(..., unique=True)` |
| 昇順 | `.filter(lambda a: a == sorted(a))` | `.map(sorted)` |

### ⑤ `.example()` は使わない

手軽だが遅く、値が偏る。この環境では `generate_cases()` を使う。

---

## 6. 動作確認のしかた

### 戦略が思った入力を作っているか見る

```sh
./runner.sh --help
./runner.sh --preview -n 5 --seed 1
```

### Python から直接覗く

```sh
uv run python -c "
from generator import generate_cases, format_case
for c in generate_cases(5, random_seed=0):
    print(repr(c)); print(format_case(c), end='---\n')
"
```

### 制約を満たしているかテストする

共通テストは `Params` や `Case` の特定のフィールドに依存しない。
問題固有の制約も検証する場合は、たとえば次を `tests/test_problem.py` に置き、問題ごとに更新する。

```python
from hypothesis import given, settings
from generator import Params, case_strategy

@given(case_strategy(Params(max_n=4, max_a=10)))
@settings(max_examples=50, deadline=None)
def test_生成されたケースは制約を満たす(case):
    assert 1 <= case.n <= 4
    assert 1 <= case.k <= case.n * (case.n + 1) // 2
    assert len(case.a) == case.n
    assert all(1 <= x <= 10 for x in case.a)
```

```sh
uv run pytest -q
```

---

## 7. ランダムテストの回し方のコツ

- **小さいケースを大量に**。反例は N=3 で出る。`Naive` が全探索なら `max_n` は 6〜8 まで。
- **まず `--seed` 固定で回す**。落ちたケースを `--skip-gen` で何度でも再現できる。
- **1 件落ちたら止める**（既定動作）。`--all` は傾向を見たいときだけ。
- **落ちたら入力を手で縮める**。`failures/000012.in` を直接編集して最小ケースを作る。

```sh
./runner.sh -n 1000 --seed 1          # 1000 ケース、最初の不一致で停止
java -cp ../out/production/classes Main < failures/000012.in
```

- `Naive` が遅すぎて `timeout` する場合は `max_n` を下げる。
- 出力が複数解を許す問題（「条件を満たす任意の解」型）は diff では比較できない。
  その場合は `Naive` 側を **検証器** にする（`Main` の出力を読んで妥当性を判定する）。

---

## 8. よくあるエラー

| エラー | 原因と対処 |
| --- | --- |
| `unrecognized arguments` | `./runner.sh --help` で今の `Params` に対応する引数を確認する |
| `Unsatisfiable` | `filter` の条件が厳しすぎる。構成的な作り方に変える |
| `DeadlineExceeded` | 生成が重い。`@settings(deadline=None)`（`generate_cases` は設定済み） |
| `FailedHealthCheck` | 1 ケースが大きすぎる／生成が遅い。`max_size` を下げる |
| `InvalidArgument: Expected a SearchStrategy but got ... (type=function)` | `@st.composite` の関数を `()` なしで渡した。`case_strategy()` と呼ぶ |
| `TypeError: unsupported operand ... 'LazyStrategy' and 'int'` | 戦略を値として計算に使っている。`draw()` してから計算するか `.map()` を使う |
