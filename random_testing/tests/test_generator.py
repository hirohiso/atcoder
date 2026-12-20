from hypothesis import strategies as st

import generator
from generator import format_case, generate_cases
from main import write_cases


def test_format_case_は各入力の末尾に改行を付ける():
    for case in generate_cases(count=10, random_seed=0):
        assert format_case(case).endswith("\n")


def test_generate_cases_は指定件数を返す():
    cases = generate_cases(count=25, random_seed=0)
    assert len(cases) == 25


def test_generate_cases_はシード指定で再現する():
    a = generate_cases(count=10, random_seed=42)
    b = generate_cases(count=10, random_seed=42)
    assert a == b


def test_generate_cases_は0件を許容する():
    assert generate_cases(count=0) == []


def test_入力が1通りでも指定件数を生成できる(monkeypatch):
    monkeypatch.setattr(generator, "case_strategy", lambda params: st.just("fixed"))
    assert generate_cases(count=20, random_seed=0) == ["fixed"] * 20


def test_write_cases_は連番ファイルを作る(tmp_path):
    cases = generate_cases(count=3, random_seed=1)
    paths = write_cases(cases, tmp_path / "cases")

    assert [p.name for p in paths] == ["000001.txt", "000002.txt", "000003.txt"]
    assert paths[0].read_text(encoding="utf-8") == format_case(cases[0])


def test_keep時は欠番があっても上書きしない(tmp_path):
    existing = tmp_path / "000002.txt"
    existing.write_text("saved")
    paths = write_cases(generate_cases(count=2, random_seed=2), tmp_path, clean=False)
    assert [p.name for p in paths] == ["000003.txt", "000004.txt"]
    assert existing.read_text() == "saved"


def test_再生成では連番以外のファイルを残す(tmp_path):
    (tmp_path / "000002.txt").write_text("old")
    (tmp_path / "manual.txt").write_text("saved")
    write_cases(generate_cases(count=1, random_seed=0), tmp_path)
    assert not (tmp_path / "000002.txt").exists()
    assert (tmp_path / "manual.txt").read_text() == "saved"
