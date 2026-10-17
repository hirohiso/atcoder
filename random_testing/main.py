"""入力ファイルを複数生成する CLI。

    uv run main.py --count 100 --out-dir cases

生成ロジック自体は generator.py にあり、こちらは
「引数を解釈してファイルに書き出す」副作用のみを担当する。
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from generator import Case, Params, format_case, generate_cases

DEFAULT_OUT_DIR = Path(__file__).parent / "cases"
DEFAULT_COUNT = 100


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ランダムな入力ファイルを生成する")
    parser.add_argument("-n", "--count", type=int, default=DEFAULT_COUNT, help="生成するケース数")
    parser.add_argument("-o", "--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="出力先ディレクトリ")
    parser.add_argument("--seed", type=int, default=None, help="乱数シード（指定すると再現可能）")
    parser.add_argument("--max-n", type=int, default=Params().max_n, help="N の最大値")
    parser.add_argument("--max-len", type=int, default=Params().max_len, help="各文字列の最大長")
    parser.add_argument("--alphabet", type=str, default=Params().alphabet, help="文字列に使う文字集合")
    parser.add_argument("--keep", action="store_true", help="出力先を消さずに追記する")
    return parser.parse_args(argv)


def write_cases(cases: list[Case], out_dir: Path, clean: bool = True) -> list[Path]:
    """ケースを `out_dir/000001.txt` 形式で書き出し、書き出したパスを返す。"""
    if clean and out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    start = len(list(out_dir.glob("*.txt")))
    paths = []
    for i, case in enumerate(cases, start=start + 1):
        path = out_dir / f"{i:06d}.txt"
        path.write_text(format_case(case), encoding="utf-8")
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    params = Params(max_n=args.max_n, max_len=args.max_len, alphabet=args.alphabet)

    cases = generate_cases(count=args.count, params=params, random_seed=args.seed)
    paths = write_cases(cases, args.out_dir, clean=not args.keep)

    print(f"{len(paths)} 件の入力を {args.out_dir} に生成しました")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
