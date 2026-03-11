#!/usr/bin/env python3
"""
ターゲット言語ファイルから日本語を含む行を抽出するCLIツール

使い方例:
  python extract_jp.py -t en.lang
  python extract_jp.py -t en -o jp_lines.txt

当該スクリプトは指定されたターゲット（ファイル名または言語コード）を基に
同ディレクトリ内のファイルを探し、その中から日本語の文字を含む行を出力します。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Iterable, List


JP_RE = re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF\u3400-\u4DBF]")


def find_target_file(target: str, base_dir: str) -> str:
    # target がファイルパスか、言語コード（en, ja など）か判定
    # まずそのままのパスを試す
    if os.path.isabs(target) and os.path.exists(target):
        return target

    candidate = os.path.join(base_dir, target)
    if os.path.exists(candidate):
        return candidate

    # 拡張子がない場合は .lang を付けて探す
    if not os.path.splitext(target)[1]:
        candidate2 = os.path.join(base_dir, f"{target}.lang")
        if os.path.exists(candidate2):
            return candidate2

    # 最後にファイル名だけで探す
    for fname in os.listdir(base_dir):
        if fname.lower() == target.lower() or fname.lower() == f"{target.lower()}.lang":
            return os.path.join(base_dir, fname)

    raise FileNotFoundError(f"ターゲットファイルが見つかりません: {target} (検索ディレクトリ: {base_dir})")


def read_lines(path: str) -> List[str]:
    # エンコーディングをいくつか試す
    encs = ["utf-8", "utf-8-sig", "cp932", "shift_jis"]
    for enc in encs:
        try:
            with open(path, "r", encoding=enc, errors="strict") as f:
                return f.readlines()
        except UnicodeDecodeError:
            continue
    # 最終手段で緩く読む
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.readlines()


def extract_japanese_lines(lines: Iterable[str]) -> List[str]:
    out = []
    for i, line in enumerate(lines, start=1):
        if JP_RE.search(line):
            # 行番号を付けて返す
            out.append(f"{i}: {line.rstrip('\n')}")
    return out


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="ターゲット言語ファイルから日本語を含む行を抽出します")
    p.add_argument("-t", "--target", required=True, help="ターゲットファイル名または言語コード（例: en, en.lang, ./langs/en.lang）")
    p.add_argument("-d", "--dir", default=".", help="ターゲットを探索するディレクトリ（既定: カレントディレクトリ）。言語ファイルがある `langs` ディレクトリを指定してください。")
    p.add_argument("-o", "--output", help="抽出結果を保存するファイル（省略時は標準出力）")
    args = p.parse_args(argv)

    base_dir = os.path.abspath(args.dir)
    try:
        target_path = find_target_file(args.target, base_dir)
    except FileNotFoundError as e:
        print(str(e), file=sys.stderr)
        return 2

    lines = read_lines(target_path)
    results = extract_japanese_lines(lines)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        print(f"{len(results)} 行を {args.output} に書き込みました")
    else:
        if not results:
            print("日本語を含む行は見つかりませんでした。")
        else:
            print("\n".join(results))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
