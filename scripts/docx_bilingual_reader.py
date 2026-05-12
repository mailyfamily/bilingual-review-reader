#!/usr/bin/env python
import argparse
import html
import json
import re
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET


CSS = """
:root {
  color-scheme: light;
  --bg: #f7f4ef;
  --panel: #ffffff;
  --ink: #1d2528;
  --muted: #677174;
  --line: #d8dedc;
  --accent: #146c63;
  --soft: #e9f2ef;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 15px/1.65 "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
}
header {
  position: sticky;
  top: 0;
  z-index: 10;
  padding: 18px 28px;
  background: rgba(247, 244, 239, 0.94);
  border-bottom: 1px solid var(--line);
  backdrop-filter: blur(10px);
}
h1 { margin: 0 0 6px; font-size: 22px; font-weight: 700; }
.meta { color: var(--muted); font-size: 13px; }
main { max-width: 1280px; margin: 0 auto; padding: 22px 24px 48px; }
.toolbar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
.chip {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 4px 10px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--panel);
  color: var(--muted);
  text-decoration: none;
  font-size: 13px;
}
.block {
  margin: 0 0 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  overflow: hidden;
  background: var(--panel);
}
.block-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 12px;
  background: var(--soft);
  border-bottom: 1px solid var(--line);
}
.anchor {
  font-family: Consolas, "Courier New", monospace;
  font-weight: 700;
  color: var(--accent);
}
.cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
.col { padding: 14px 16px; min-width: 0; }
.col + .col { border-left: 1px solid var(--line); }
.label {
  margin-bottom: 8px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.text { white-space: pre-wrap; overflow-wrap: anywhere; }
.analysis {
  padding: 10px 16px 12px;
  border-top: 1px solid var(--line);
  background: #fbfaf7;
  color: #435052;
}
@media (max-width: 760px) {
  header { padding: 14px 16px; }
  main { padding: 16px 12px 36px; }
  .cols { grid-template-columns: 1fr; }
  .col + .col { border-left: 0; border-top: 1px solid var(--line); }
}
"""


def extract_docx(path: Path) -> tuple[list[str], list[str]]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        media = [name for name in zf.namelist() if name.startswith("word/media/")]

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs = []
    for para in root.findall(".//w:p", ns):
        text = "".join((t.text or "") for t in para.findall(".//w:t", ns)).strip()
        if text:
            paragraphs.append(text)
    return paragraphs, media


def load_translations(path: str | None) -> dict[int, str]:
    if not path:
        return {}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {int(k): str(v) for k, v in raw.items()}


def stable_id(index: int) -> str:
    return f"P{index:03d}"


def is_heading(text: str) -> bool:
    stripped = text.strip()
    if len(stripped) <= 36 and not stripped.endswith((".", "。", ";", "；")):
        return True
    return bool(re.match(r"^\d+(\.\d+)*\.?\s+\S", stripped))


def category(index: int, text: str) -> str:
    if index <= 12 and any(ch >= "\u4e00" and ch <= "\u9fff" for ch in text):
        return "front-matter"
    if re.search(r"(katalog|目录|table of contents|inhalt)", text, re.I):
        return "table-of-contents"
    if is_heading(text):
        return "heading"
    return "body"


def hint_for(cat: str, text: str) -> str:
    if cat == "front-matter":
        return "前置材料：用于识别文档来源、作者或声明。"
    if cat == "table-of-contents":
        return "目录材料：用于定位报告结构。"
    if cat == "heading":
        return "章节标题：用于组织审阅路径。"
    terms = []
    for term in ["Seefracht", "FCL", "Carrier", "Local Charges", "Bill of Lading", "Telex Release", "Shipping Instructions", "TEU"]:
        if term.lower() in text.lower():
            terms.append(term)
    if terms:
        return "正文段落：保留原文逻辑，适合对照翻译和内容分析。关键词：" + ", ".join(terms) + "。"
    return "正文段落：保留原文逻辑，适合对照翻译和内容分析。"


def build_blocks(paragraphs: list[str], translations: dict[int, str]) -> list[dict]:
    blocks = []
    for i, original in enumerate(paragraphs, 1):
        cat = category(i, original)
        blocks.append(
            {
                "id": stable_id(i),
                "source_paragraph": i,
                "category": cat,
                "is_heading": is_heading(original),
                "original": original,
                "translation": translations.get(i, original),
                "analysis_hint": hint_for(cat, original),
            }
        )
    return blocks


def write_html(path: Path, source_file: Path, blocks: list[dict], media_count: int) -> None:
    nav = []
    for block in blocks:
        if block["category"] != "body" or block["is_heading"]:
            label = block["original"].replace("\n", " ")
            if len(label) > 30:
                label = label[:27] + "..."
            nav.append(f'<a class="chip" href="#{block["id"]}">{html.escape(block["id"])} {html.escape(label)}</a>')

    sections = []
    for block in blocks:
        marker = "heading" if block["is_heading"] else block["category"]
        sections.append(
            f"""
      <section class="block" id="{block['id']}">
        <div class="block-head">
          <div><span class="anchor">{block['id']}</span> · source paragraph {block['source_paragraph']} · {html.escape(marker)}</div>
          <a class="chip" href="#{block['id']}">anchor</a>
        </div>
        <div class="cols">
          <div class="col">
            <div class="label">Original</div>
            <div class="text">{html.escape(block['original'])}</div>
          </div>
          <div class="col">
            <div class="label">中文对照</div>
            <div class="text">{html.escape(block['translation'])}</div>
          </div>
        </div>
        <div class="analysis"><strong>分析提示：</strong>{html.escape(block['analysis_hint'])}</div>
      </section>
"""
        )

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bilingual Review Reader</title>
  <style>{CSS}</style>
</head>
<body>
  <header>
    <h1>{html.escape(source_file.stem)}</h1>
    <div class="meta">双语对照审阅 · {len(blocks)} paragraphs · {media_count} media resources · anchors P001-P{len(blocks):03d}</div>
  </header>
  <main>
    <nav class="toolbar">{''.join(nav)}</nav>
    {''.join(sections)}
  </main>
</body>
</html>
"""
    path.write_text(doc, encoding="utf-8")


def write_markdown(path: Path, source_file: Path, blocks: list[dict], media_count: int) -> None:
    lines = [
        f"# {source_file.stem}",
        "",
        "> Bilingual review reader: original text, Chinese counterpart, stable anchors, and review hints.",
        "",
        "## Metadata",
        "",
        f"- Source file: `{source_file}`",
        f"- Extracted paragraphs: {len(blocks)}",
        f"- Media resources recorded: {media_count}",
        "- Anchor scheme: `P001`, `P002`, ...",
        "",
    ]
    for block in blocks:
        marker = "heading" if block["is_heading"] else block["category"]
        lines.extend(
            [
                f"### {block['id']} · source paragraph {block['source_paragraph']} · {marker}",
                "",
                "**Original**",
                "",
                block["original"],
                "",
                "**中文对照**",
                "",
                block["translation"],
                "",
                "**分析提示**",
                "",
                block["analysis_hint"],
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_notes(path: Path, source_file: Path, blocks: list[dict], media: list[str], used_translations: bool) -> None:
    lines = [
        "# Bilingual Review Notes",
        "",
        f"- Source file: `{source_file}`",
        f"- Non-empty paragraphs extracted: {len(blocks)}",
        f"- Embedded media resources found: {len(media)}",
        f"- Translation source: {'provided translation map' if used_translations else 'placeholder copied from original; refine before final bilingual delivery'}",
        "- Paragraph order follows `word/document.xml` reading order.",
        "",
        "## Media",
        "",
    ]
    lines.extend([f"- `{item}`" for item in media] or ["- No media resources found."])
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a bilingual review reader from a DOCX file.")
    parser.add_argument("--input", required=True, help="Path to .docx file")
    parser.add_argument("--out-dir", default=".", help="Output directory")
    parser.add_argument("--basename", default="bilingual_review", help="Output basename")
    parser.add_argument("--translations", help="Optional JSON mapping source paragraph numbers to Chinese translations")
    args = parser.parse_args()

    source_file = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    translations = load_translations(args.translations)
    paragraphs, media = extract_docx(source_file)
    blocks = build_blocks(paragraphs, translations)

    source_map = {
        "source_file": str(source_file),
        "paragraph_count": len(blocks),
        "media_count": len(media),
        "media": media,
        "id_scheme": "P001, P002, ... by original non-empty docx paragraph order",
        "blocks": blocks,
    }

    (out_dir / f"{args.basename}_source_map.json").write_text(json.dumps(source_map, ensure_ascii=False, indent=2), encoding="utf-8")
    write_html(out_dir / f"{args.basename}_reader.html", source_file, blocks, len(media))
    write_markdown(out_dir / f"{args.basename}_reader.md", source_file, blocks, len(media))
    write_notes(out_dir / f"{args.basename}_notes.md", source_file, blocks, media, bool(translations))

    print(f"paragraphs={len(blocks)} media={len(media)}")
    print(out_dir / f"{args.basename}_reader.html")
    print(out_dir / f"{args.basename}_reader.md")
    print(out_dir / f"{args.basename}_source_map.json")
    print(out_dir / f"{args.basename}_notes.md")


if __name__ == "__main__":
    main()
