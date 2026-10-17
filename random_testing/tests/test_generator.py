import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from generator import Case, Params, case_strategy, format_case, generate_cases  # noqa: E402
from hypothesis import given, settings  # noqa: E402
from main import write_cases  # noqa: E402


def test_format_case_は入力形式どおりに整形する():
    case = Case(n=3, k=2, words=("12", "0", "345"))
    assert format_case(case) == "3 2\n12 0 345\n"


def test_generate_cases_は指定件数を返す():
    cases = generate_cases(count=25, random_seed=0)
    assert len(cases) == 25


def test_generate_cases_はシード指定で再現する():
    a = generate_cases(count=10, random_seed=42)
    b = generate_cases(count=10, random_seed=42)
    assert a == b


def test_generate_cases_は0件を許容する():
    assert generate_cases(count=0) == []


@given(case_strategy(Params(max_n=4, max_len=2)))
@settings(max_examples=50, deadline=None)
def test_生成されたケースは制約を満たす(case: Case):
    assert 1 <= case.n <= 4
    assert 1 <= case.k <= case.n
    assert len(case.words) == case.n
    assert all(1 <= len(w) <= 2 and w.isdigit() for w in case.words)


def test_write_cases_は連番ファイルを作る(tmp_path):
    cases = generate_cases(count=3, random_seed=1)
    paths = write_cases(cases, tmp_path / "cases")

    assert [p.name for p in paths] == ["000001.txt", "000002.txt", "000003.txt"]
    assert paths[0].read_text(encoding="utf-8") == format_case(cases[0])


def test_write_cases_はkeep時に追記する(tmp_path):
    out = tmp_path / "cases"
    write_cases(generate_cases(count=2, random_seed=1), out)
    write_cases(generate_cases(count=2, random_seed=2), out, clean=False)

    assert sorted(p.name for p in out.glob("*.txt")) == [
        "000001.txt",
        "000002.txt",
        "000003.txt",
        "000004.txt",
    ]
