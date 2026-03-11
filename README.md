
# pexserver 翻訳リポジトリ

このリポジトリは pexserver の言語ファイル（`.lang`）の翻訳・校正を管理するためのものです。翻訳での貢献は大歓迎です。

## 主な内容
- `en.lang` — 英語原文（参考）
- `ja.lang` — 日本語翻訳
- `tool/` — 翻訳補助スクリプト（抽出 / 自動翻訳など）

## 参加方法（簡易）
詳しい手順は `CONTRIBUTING.md` をご覧ください。

1. リポジトリをフォーク
2. 新しいブランチを作成（例: `feat/translate-xxx`、`fix/typo-ja`）
3. `.lang` ファイルの値（訳文）を編集（キーは変更しない）
4. コミットして Pull Request を作成

PR 作成時は `PULL_REQUEST_TEMPLATE.md` のガイドに従ってください。

## 重要ファイル
- CONTRIBUTING: `CONTRIBUTING.md` — 貢献ルールと手順
- LICENSE: `LICENSE` — ライセンス（MIT）
- 行動規範: `CODE_OF_CONDUCT.md`
- PR テンプレート: `.github/PULL_REQUEST_TEMPLATE.md`
- Issue テンプレート: `.github/ISSUE_TEMPLATE/`

## ツール
- 自動翻訳（参考）:

	tool/translate_lang.py -s ja.lang -t en.lang --src-lang ja --tgt-lang en --workers 16

自動翻訳はあくまで補助です。必ず人の校正を行ってください。

## ライセンス
本リポジトリは `LICENSE`（MIT）で公開しています。

---
ご協力ありがとうございます — 翻訳の精度向上にあなたの力を貸してください！

