"""入力ケースの定義と生成ロジック（副作用なし）。

問題ごとに書き換えるのは Params / Case / case_strategy() / format_case()。
ファイル入出力や CLI の扱いは main.py 側に閉じている。
"""

from __future__ import annotations

from dataclasses import dataclass

from hypothesis import HealthCheck, Phase, given, seed as hypothesis_seed, settings
from hypothesis import strategies as st

# ---------------------------------------------------------------------------
# ここから下が「問題ごとに書き換える」部分
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Params:
    """既定値付きのフィールドが自動で CLI 引数になる（例: max_a → --max-a）。"""

    max_n: int = 8
    max_a: int = 10**9

    def __post_init__(self) -> None:
        if self.max_n < 1 or self.max_a < 1:
            raise ValueError("max_n と max_a は 1 以上にしてください")


@dataclass(frozen=True)
class Case:
    """1 ケース分の入力。

    現在の対象問題の入力形式::

        N K
        A_1 A_2 ... A_N
    """

    n: int
    k: int
    a: tuple[int, ...]


@st.composite
def case_strategy(draw, params: Params = Params()) -> Case:
    """Case を生成する hypothesis 戦略。"""
    n = draw(st.integers(min_value=1, max_value=params.max_n))
    k = draw(st.integers(1, n * (n + 1) // 2))
    a = draw(st.lists(st.integers(1, params.max_a), min_size=n, max_size=n))
    return Case(n=n, k=k, a=tuple(a))


def format_case(case: Case) -> str:
    """Case を実際の入力ファイルの中身（末尾改行あり）に変換する純粋関数。"""
    lines = [f"{case.n} {case.k}", " ".join(map(str, case.a))]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# ここから下は問題に依存しない共通処理
# ---------------------------------------------------------------------------


def generate_cases(
    count: int,
    params: Params = Params(),
    random_seed: int | None = None,
) -> list[Case]:
    """hypothesis に `count` 件のケースを生成させて返す。

    hypothesis は本来「反例を探す」ためのライブラリなので、
    生成フェーズ (`Phase.generate`) だけを回して出てきた値を収集する形で使う。

    max_examples は上限なので、探索空間が小さければ複数回に分けて補う。
    同じ入力が複数回含まれることがある。
    """
    if count <= 0:
        return []

    collected: list[Case] = []
    strategy = case_strategy(params)

    def run_once(max_examples: int, offset: int) -> None:
        @settings(
            max_examples=max_examples,
            database=None,
            deadline=None,
            phases=(Phase.generate,),
            suppress_health_check=list(HealthCheck),
        )
        @given(strategy)
        def collect(case: Case) -> None:
            if len(collected) < count:
                collected.append(case)

        if random_seed is not None:
            collect = hypothesis_seed(random_seed + offset)(collect)
        collect()

    attempt = 0
    while len(collected) < count:
        before = len(collected)
        run_once(max_examples=count - before, offset=attempt)
        if len(collected) == before:
            raise RuntimeError("ケースを生成できませんでした。case_strategy の制約を確認してください。")
        attempt += 1

    return collected
