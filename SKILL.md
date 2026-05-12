---
name: bilingual-review-reader
description: Create bilingual side-by-side review readers for student papers, internship reports, essays, theses, or professional documents. Use when the user wants a document organized for bilingual comparison, Chinese translation, paragraph-by-paragraph review, stable anchors such as P001, a source map, Markdown/HTML reader output, or a left-original/right-Chinese审阅界面 from .docx, PDF, pasted text, or similar source material.
---

# Bilingual Review Reader

Turn a document into a source-grounded bilingual review artifact:

- left column: original text
- right column: Chinese translation or explanation
- stable paragraph anchors such as `P001`
- source map for follow-up questions
- optional reviewer hints, terminology, and section index

This skill is best for student reports, essays, internship reports, theses, applications, and teaching/review workflows. It is not a formal grading rubric by default; preserve the student's original wording unless the user asks for correction.

## Default Outputs

Create these files in the current working directory unless the user specifies another folder:

- `bilingual_review_reader.html`: primary side-by-side review interface
- `bilingual_review_reader.md`: plain Markdown companion
- `bilingual_review_source_map.json`: stable anchors and source data
- `bilingual_review_notes.md`: extraction, translation, and uncertainty notes

Use source-specific names when helpful, for example `german_report_bilingual.html`.

## Workflow

1. Identify source type: `.docx`, PDF, pasted text, or another text-bearing file.
2. Extract the full document in reading order before translating.
3. Preserve front matter, table of contents, headings, body, references, appendices, and acknowledgements as separate categories when detectable.
4. Assign stable IDs in original document order: `P001`, `P002`, ...
5. Translate for meaning into Chinese while preserving names, numbers, institutions, citations, dates, technical terms, and document-specific wording.
6. Add brief analysis hints for review: section purpose, key terms, logic role, and obvious uncertainty. Do not over-correct unless requested.
7. Generate HTML with a left/right column layout and Markdown with the same anchors.
8. Generate a JSON source map with every anchor, original text, translation, source position, category, and hint.
9. Verify by sampling beginning, middle, and end anchors.

## DOCX Quick Start

For `.docx`, prefer the bundled script:

```bash
python <skill>/scripts/docx_bilingual_reader.py --input "<file.docx>" --out-dir "<output-dir>" --basename bilingual_review
```

The script extracts non-empty Word paragraphs, records embedded media paths, and writes HTML, Markdown, source map, and notes. It can accept a translation map JSON if you already have translations:

```bash
python <skill>/scripts/docx_bilingual_reader.py --input "<file.docx>" --out-dir "<output-dir>" --translations translations.json
```

Translation map format:

```json
{
  "1": "第一段中文",
  "2": "第二段中文"
}
```

If no translation map is provided, the script uses the original text as a placeholder. In that case, update the generated files with actual translations before presenting them as bilingual output.

## HTML Requirements

The HTML reader should:

- use a responsive two-column grid on desktop
- stack columns on mobile
- keep each paragraph in one review block
- show anchor, source position, original, Chinese, and analysis hint
- include a section/heading navigation area
- use UTF-8 and avoid external dependencies

## Review Behavior

When answering follow-up questions, cite anchors:

- `P042` for one paragraph
- `P067-P072` for a range
- include the original source position when useful

For student writing, distinguish clearly between:

- translation or explanation
- content analysis
- language correction
- grading or rubric feedback

Do not silently rewrite student prose into a polished version unless the user asks for polishing or correction.
