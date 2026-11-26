---
name: chino-study-notes
description: >-
  Convert lecture PDFs, slides, or raw class notes into highly readable Markdown
  and interactive HTML study notes featuring tagged Chino character callout cards.
  Use whenever the user asks to summarize a lecture, organize class PDFs/notes,
  make a study guide, or convert study markdown into HTML.
---

# Chino Study Notes Generator

Generate clean, scannable study notes in a **hybrid workflow**:
1. **Readable `.md` source** in `notes/` (styled cleanly for VS Code Markdown Preview).
2. **Interactive `.html` study sheet** compiled locally via `scripts/md_to_html.py` (zero external API cost, sticky TOC, light/dark mode, printable PDF layout, Chino speech bubbles).

## Character Asset Map (`CHINO/`)

Always read [characters.json](./resources/characters.json) when mapping situations to images, or follow this quick table:

| Tag | Image File (`CHINO/`) | Use When |
| :--- | :--- | :--- |
| `explain` | `20180803235713.png` | Chapter intro, learning objectives, roadmap |
| `concept` | `20180803235911.png` | Core definitions and calm principle explanations |
| `tip` | `20180803235748.png` | Intuitive analogies, memory tricks, practical tips |
| `important` | `20180803235550.png` | Must-know exam points and critical rules |
| `warning` | `20180803235725.png` | Common mistakes, traps, edge cases |
| `difficult` | `20180803235722.png` | Hard/abstract parts broken into simple steps |
| `quiz` | `20180803235756.png` | Self-check questions and active recall |
| `faq` | `20180803235758.png` | "Why does it work like this?" Q&A |
| `cheer` | `20180803235808.png` | Practice challenges, code examples, encouragement |
| `break` | `20180803235816.png` | Mid-chapter 3-line recap / breather |
| `summary` | `20180803235851.png` | Final key-takeaways checklist & wrap-up |

## Workflow

### Step 1: Extract Lecture Content (Especially PDFs)
- For PDF files (e.g., in `materials/`), run the local extractor first so no slide or page is skipped:
  ```powershell
  python .agents/skills/chino-study-notes/scripts/extract_pdf.py "<pdf_path>" --out "<temp_txt_path>"
  ```
- Inspect the extracted text (or read `.md`/`.txt` source directly). If the PDF has many pages (e.g., 30+), read it in chunks and cover all sections systematically.
- If the PDF relies heavily on diagrams or scanned slides where text extraction is sparse, mention which pages lacked extractable text or inspect key pages directly if needed.

### Step 2: Draft the Structured Markdown Note (`notes/<topic>.md`)
Follow [note-format.md](./references/note-format.md) strictly:
- **Top Metadata & Roadmap**: Title (`#`), 3-line overview, and a `[!chino:explain]` callout introducing what this lecture covers.
- **Scan-friendly layout**:
  - Preserve full explanatory depth, derivations, intermediate steps, and worked examples from the source lecture/notes rather than over-condensing into bare bullet summaries.
  - Break long walls of text into digestible paragraphs (<= 3 lines), numbered derivations, **Markdown tables** for comparisons, and **`mermaid` diagrams** for flows/decision trees.
  - **Mermaid syntax safety**: Always wrap node labels with double quotes `["..."]` (avoid literal `[` `]` inside labels) and wrap edge labels containing parentheses/quotes/symbols in quotes (`-->|"label (info)"|`).
  - Bold key terms (`**핵심 용어**`) and include clean code blocks or math (`$...$`, `$$...$$`) where appropriate.
- **Purposeful Chino Callouts & Stickers**:
  - Place 4–8 Chino callouts across a typical lecture note (not on every single paragraph—reserve them for intro, tricky parts, analogies, warnings, mid-recap, quiz, and final summary).
  - Mix standard overhang cards (`> [!chino:<tag>]`) with 1–2 lightweight boxless stickers (`> [!chino-sticker:<tag>]`, e.g., for `break` or `cheer`) so the page feels lively like stickers on a study notebook.
  - Always include `<img src="../CHINO/<file>" width="76" alt="chino:<tag>">` (or `alt="chino-sticker:<tag>"`) inside the callout (use the correct relative path from the `.md` file to `CHINO/`).
- **Active Recall Section**:
  - End with a `[!chino:quiz]` block + 2–4 questions using `<details><summary>정답 및 해설 보기</summary>...</details>`, followed by a `[!chino:summary]` wrap-up checklist.

### Step 3: Build Single HTML or Incremental Course Book

#### Option A: Single Standalone Note (`notes/<topic>.html`)
Run the zero-dependency local converter script:
```powershell
python .agents/skills/chino-study-notes/scripts/md_to_html.py "notes/<topic>.md"
```
- Add `--embed` if the user wants a single self-contained HTML file with base64-embedded Chino images (handy for sharing or opening on a tablet).

#### Option B: Incremental Course Book (`notes/<subject>/` + Unified HTML)
Use this whenever the user is building notes week-by-week / chapter-by-chapter for a course (or asks to add a new lecture to an existing subject book):
1. Save the section Markdown inside `notes/<subject>/<code_slug>_<topic>.md` (use `../../CHINO/<file>` for image paths so VS Code Preview works).
2. Register the section in `notes/<subject>/book_manifest.json` and rebuild the unified multi-chapter HTML in one command:
   ```powershell
   python .agents/skills/chino-study-notes/scripts/build_book.py "notes/<subject>/book_manifest.json" `
     --add --group "Chapter X. 챕터명" --id "3-4" --code "3.4" `
     --label "단원 제목" --file "3_4_단원제목.md" --keywords "검색 키워드"
   ```
   - If `book_manifest.json` does not exist yet, `--add` creates it automatically (optionally pass `--title "<과목명> 치노 통합 과외노트"`).
   - If `--id` already exists in that group, `--add` updates the entry in place without duplicating it.
   - To export a portable single-file book for tablet/mobile, append `--embed`.

### Step 4: Verify Output
- Confirm the `.md` and `.html` outputs exist and the script exited with code `0` without missing image warnings or Mermaid syntax issues.
- Share clickable links to both the new `.md` (for VS Code preview/editing) and the `.html` (single note or unified course book) in your response.
