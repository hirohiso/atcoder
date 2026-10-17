"""入力ケースの定義と生成ロジック（副作用なし）。

問題ごとに書き換えるのは `Params` / `case_strategy()` / `format_case()` の 3 つだけ。
ファイル入出力や CLI の扱いは main.py 側に閉じている。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from hypothesis import HealthCheck, Phase, given, seed as hypothesis_seed, settings
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

# ---------------------------------------------------------------------------
# ここから下が「問題ごとに書き換える」部分
# ---------------------------------------------------------------------------

#: Naive.java が全順列を試すため、N は階乗オーダーに耐えられる範囲に抑える
DEFAULT_MAX_N = 8
DEFAULT_MAX_LEN = 5
DEFAULT_ALPHABET = "abxz"


@dataclass(frozen=True)
class Params:
    """生成するケースの上限値。CLI から上書きできる。"""

    max_n: int = DEFAULT_MAX_N
    max_len: int = DEFAULT_MAX_LEN
    alphabet: str = DEFAULT_ALPHABET


@dataclass(frozen=True)
class Case:
    """1 ケース分の入力。

    現在の対象問題の入力形式::

        N K
        S_1 S_2 ... S_N
    """

    t : int
    n: int
    a: tuple[int , ...] = field(default_factory=tuple)


@st.composite
def case_strategy(draw, params: Params = Params()) -> Case:
    """Case を生成する hypothesis 戦略。"""
    t = draw(st.integers(min_value=1, max_value=1))
    n = draw(st.integers(min_value=1, max_value=5))
    a = draw(st.lists(st.integers(1, 32), min_size=n, max_size=n))
    return Case(t = t , n=n, a=tuple(a))


def format_case(case: Case) -> str:
    """Case を実際の入力ファイルの中身（末尾改行あり）に変換する純粋関数。"""
    lines = [f"{case.t} {case.n}", " ".join(map(str,case.a))]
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

    注意: hypothesis は 1 回の実行内で同じ値を二度生成しない。
    そのため探索空間そのものが `count` より狭いと何度回しても埋まらない。
    `max_examples` は上限であって保証値でもないため、補充ループで埋めつつ、
    それでも足りなければ空間が狭すぎるものとしてエラーにする。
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
        run_once(max_examples=count - len(collected), offset=attempt)
        attempt += 1
        if attempt > 10:  # 生成が進まない戦略を書いてしまった場合の保険
            raise RuntimeError(
                f"{count} 件生成できませんでした（{len(collected)} 件で停止）。"
                f"case_strategy が作れる相異なる入力が {len(collected)} 通り程度しか"
                "ない可能性があります。max_n / max_len / alphabet を広げるか、"
                "--count を減らしてください。"
            )

    return collected[:count]
