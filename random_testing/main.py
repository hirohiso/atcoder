"""generator.py の Params を CLI から指定し、入力を表示または保存する。"""

from __future__ import annotations

import argparse
import secrets
import sys
from dataclasses import fields, replace
from pathlib import Path

import generator

DEFAULT_OUT_DIR = Path(__file__).parent / "cases"
DEFAULT_COUNT = 100
# main.py と runner.sh が既に使っている名前は --param-... として公開する。
RESERVED_NAMES = {"help", "count", "out_dir", "seed", "keep", "preview", "skip_gen", "all", "timeout"}


def add_param_options(parser: argparse.ArgumentParser, defaults: generator.Params) -> dict[str, str]:
    """Params のフィールドを引数に登録し、フィールド名と引数名の対応を返す。"""
    group = parser.add_argument_group("生成条件（generator.py の Params）")
    used = RESERVED_NAMES.copy()
    names = {}
    for f in fields(defaults):
        if not f.init:
            continue
        default = getattr(defaults, f.name)
        if type(default) not in (int, float, str, bool):
            continue

        is_bool = isinstance(default, bool)
        # BooleanOptionalAction は --no- で始まる指定を常に False と解釈する。
        name = "param_" + f.name if is_bool and f.name.startswith("no_") else f.name
        while name in used or (is_bool and f"no_{name}" in used):
            name = "param_" + name
        used.add(name)
        names[f.name] = name
        option = "--" + name.replace("_", "-")
        help_text = f.metadata.get("help", f.name) + "（既定 %(default)s）"
        if is_bool:
            used.add(f"no_{name}")
            group.add_argument(
                option, action=argparse.BooleanOptionalAction, default=default, help=help_text
            )
        else:
            group.add_argument(option, type=type(default), default=default, help=help_text)
    return names


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ランダムな入力ファイルを生成する",
        allow_abbrev=False,
    )
    parser.add_argument(
        "-n", "--count", type=int, default=DEFAULT_COUNT, help="生成件数（既定 %(default)s）"
    )
    parser.add_argument("-o", "--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="出力先ディレクトリ")
    parser.add_argument("--seed", type=int, help="再現用の乱数シード（省略時は自動選択）")
    parser.add_argument("--keep", action="store_true", help="既存の連番ファイルに追記する")
    parser.add_argument("--preview", action="store_true", help="ファイルを書かずに入力を表示する")

    defaults = generator.Params()
    names = add_param_options(parser, defaults)

    args = parser.parse_args(argv)
    if args.count < 1:
        parser.error("--count は 1 以上にしてください")
    try:
        values = {field: getattr(args, name) for field, name in names.items()}
        args.params = replace(defaults, **values)
    except ValueError as exc:
        parser.error(str(exc))
    return args


def write_cases(cases: list[generator.Case], out_dir: Path, clean: bool = True) -> list[Path]:
    """生成した連番ファイルだけを入れ替える。追記時は欠番があっても末尾から始める。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    start = 0
    for path in out_dir.glob("*.txt"):
        if not path.is_file() or len(path.stem) < 6 or not path.stem.isdecimal():
            continue
        if clean:
            path.unlink()
        else:
            start = max(start, int(path.stem))

    paths = []
    for i, case in enumerate(cases, start=start + 1):
        path = out_dir / f"{i:06d}.txt"
        path.write_text(generator.format_case(case), encoding="utf-8")
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    seed = args.seed if args.seed is not None else secrets.randbits(32)
    print(f"生成条件 {args.params}  --seed {seed}", file=sys.stderr)
    cases = generator.generate_cases(count=args.count, params=args.params, random_seed=seed)
    if args.preview:
        for i, case in enumerate(cases, start=1):
            print(f"--- {i:06d}.txt ---")
            print(generator.format_case(case), end="")
        return 0

    paths = write_cases(cases, args.out_dir, clean=not args.keep)
    print(f"{len(paths)} 件の入力を {args.out_dir} に生成しました")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
