# Bilingual Review Reader

Codex skill for turning student papers, internship reports, essays, theses, and professional documents into bilingual side-by-side review readers.

## What It Generates

- `*_reader.html`: left-original / right-Chinese review interface
- `*_reader.md`: Markdown companion
- `*_source_map.json`: stable paragraph anchors such as `P001`
- `*_notes.md`: extraction and translation notes

## Install

Install with Codex's skill installer from this repository root, or copy this folder into your Codex skills directory:

```text
~/.codex/skills/bilingual-review-reader
```

Restart Codex after installation.

## Example Use

Ask Codex:

```text
请用双语对照审阅整理这个 Word 文档，生成左右双栏 HTML、Markdown 和 source map。
```

For `.docx` files, the bundled script can be used directly:

```bash
python scripts/docx_bilingual_reader.py --input "report.docx" --out-dir "." --basename "report"
```
