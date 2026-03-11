#!/usr/bin/env python3
"""
Google Free Translate を使って言語ファイルを翻訳するツール

使い方例:
  python translate_lang.py -s ja.lang -t en.lang -d .

注意:
 - `_meta.language_name=` と `_meta.language_code=` の行は翻訳せずにそのままコピーします（メタ情報として保持）。
 - キー（左辺）はそのままにし、値（右辺）のテキストのみ翻訳します。
 - プレースホルダ ({0} 等)、色コード（§a 等）、およびエスケープされた改行（\n）は翻訳前にマスクし、復元します。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.parse
import urllib.request
from typing import List, Tuple


META_NAME = "_meta.language_name"
META_CODE = "_meta.language_code"

PLACEHOLDER_RE = re.compile(r"(\{\d+\})")
COLORSEQ_RE = re.compile(r"(?:§.)+")
ESCAPED_NL_RE = re.compile(r"\\n")


def detect_lang_from_meta(lines: List[str]) -> Tuple[str, str]:
    src = "auto"
    for ln in lines:
        if ln.startswith(META_CODE + "="):
            src = ln.split("=", 1)[1].strip()
            break
    return src


def mask_text(text: str) -> Tuple[str, List[str]]:
    tokens = []

    def add_token(val: str) -> str:
        idx = len(tokens)
        tokens.append(val)
        return f"__T{idx}__"

    # mask placeholders
    text = PLACEHOLDER_RE.sub(lambda m: add_token(m.group(1)), text)
    # mask color/code sequences
    text = COLORSEQ_RE.sub(lambda m: add_token(m.group(0)), text)
    # mask escaped newlines
    text = ESCAPED_NL_RE.sub(lambda m: add_token("\\n"), text)

    return text, tokens


def unmask_text(text: str, tokens: List[str]) -> str:
    for i, val in enumerate(tokens):
        text = text.replace(f"__T{i}__", val)
    return text


def translate_text(text: str, src_lang: str, tgt_lang: str, sleep_secs: float = 0.0) -> str:
    if not text.strip():
        return text

    # Use Google Translate free endpoint
    base = "https://translate.googleapis.com/translate_a/single"
    params = {
        "client": "gtx",
        "sl": src_lang,
        "tl": tgt_lang,
        "dt": "t",
        "q": text,
    }
    url = base + "?" + urllib.parse.urlencode(params)

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = res.read().decode("utf-8")
    # parse returned JSON
    try:
        parsed = json.loads(data)
        # translated segments in parsed[0]
        parts = [seg[0] for seg in parsed[0] if seg[0] is not None]
        translated = "".join(parts)
    except Exception:
        # fallback: return original
        translated = text

    # optional small pause to be polite to the free API
    if sleep_secs:
        time.sleep(sleep_secs)
    return translated


def process_file(src_path: str, tgt_path: str, src_lang: str | None, tgt_lang: str | None, workers: int = 8) -> int:
    lines = []
    # try encodings
    for enc in ("utf-8", "utf-8-sig", "cp932", "shift_jis"):
        try:
            with open(src_path, "r", encoding=enc) as f:
                lines = f.readlines()
            break
        except Exception:
            continue

    if not lines:
        print(f"Failed to read source file: {src_path}", file=sys.stderr)
        return 2

    detected = detect_lang_from_meta(lines)
    if not src_lang:
        src_lang = detected or "ja"

    # If tgt_lang not given, try derive from tgt_path name
    if not tgt_lang:
        name = os.path.basename(tgt_path)
        m = re.match(r"([a-z]{2})(?:\.|$)", name, re.I)
        tgt_lang = m.group(1) if m else "en"

    out_lines: List[str] = []

    # 事前に翻訳対象の行を収集して並列で翻訳
    entries = []  # list of (idx, key, val, masked, tokens)
    for idx, ln in enumerate(lines):
        stripped = ln.rstrip("\n")
        if stripped.startswith(META_NAME + "=") or stripped.startswith(META_CODE + "="):
            continue
        if "=" not in stripped:
            continue
        key, val = stripped.split("=", 1)
        masked, tokens = mask_text(val)
        only_tokens = re.fullmatch(r"(?:__T\d+__\s*)+", masked)
        if only_tokens:
            # not translatable
            continue
        entries.append((idx, key, val, masked, tokens))

    total = len(entries)
    if total == 0:
        print("No translatable entries found. Copying file with meta preserved.")

    # 翻訳を並列実行
    translated_map = {}  # idx -> translated_masked
    if total:
        print(f"Translating {total} entries using {workers} workers...")
        with ThreadPoolExecutor(max_workers=workers) as ex:
            future_to_idx = {ex.submit(translate_text, e[3], src_lang, tgt_lang): e for e in entries}
            done = 0
            for fut in as_completed(future_to_idx):
                idx, key, val, masked, tokens = future_to_idx[fut]
                try:
                    translated_masked = fut.result()
                except Exception:
                    translated_masked = masked
                translated_map[idx] = (translated_masked, tokens, key)
                done += 1
                pct = (done / total) * 100
                msg = f"Progress: {done}/{total} ({pct:.1f}%) - {key}"
                print(msg.ljust(80), end="\r", flush=True)
        print()

    # 結果を元に出力行を作成
    for idx, ln in enumerate(lines):
        stripped = ln.rstrip("\n")
        if stripped.startswith(META_NAME + "=") or stripped.startswith(META_CODE + "="):
            out_lines.append(stripped)
            continue
        if "=" not in stripped:
            out_lines.append(stripped)
            continue

        key, val = stripped.split("=", 1)
        if idx in translated_map:
            translated_masked, tokens, _ = translated_map[idx]
            translated = unmask_text(translated_masked, tokens)
        else:
            # not translated (only tokens or empty)
            translated = unmask_text(*mask_text(val))

        out_lines.append(f"{key}={translated}")

    # 改行で終わるように書き込む
    with open(tgt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines) + "\n")

    # 進捗表示の改行を入れる
    if total:
        print()
    print(f"Wrote translated file to: {tgt_path}")
    return 0


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Translate lang file using Google Free Translate API")
    p.add_argument("-s", "--source", required=True, help="Source lang file (e.g. ja.lang)")
    p.add_argument("-t", "--target", required=True, help="Target output file (e.g. en.lang)")
    p.add_argument("--src-lang", help="Source language code (optional). If omitted, will read from source meta or use 'auto'")
    p.add_argument("--tgt-lang", help="Target language code (optional). If omitted, will infer from target filename or use 'en'")
    p.add_argument("--workers", type=int, default=8, help="Number of parallel worker threads to use for translation (default: 8)")
    args = p.parse_args(argv)

    src_path = args.source
    tgt_path = args.target

    return process_file(src_path, tgt_path, args.src_lang, args.tgt_lang, args.workers)


if __name__ == "__main__":
    raise SystemExit(main())
