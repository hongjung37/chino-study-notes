"""Convert Chino-tagged Markdown study notes into interactive HTML notes."""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CHARACTERS_JSON = SKILL_DIR / "resources" / "characters.json"

CHINO_CALLOUT_RE = re.compile(r"^\[!chino:([^\]]+)\]\s*(.*)$", re.IGNORECASE)
CHINO_STICKER_RE = re.compile(r"^\[!(?:chino-)?sticker:([^\]]+)\]\s*(.*)$", re.IGNORECASE)
GH_CALLOUT_RE = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$", re.IGNORECASE)
CHINO_IMG_LINE_RE = re.compile(
    r"^\s*(?:<img\b[^>]*>|!\[[^\]]*\]\([^)]*\))\s*$", re.IGNORECASE
)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
UL_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
OL_RE = re.compile(r"^(\s*)\d+\.\s+(.*)$")
TASK_RE = re.compile(r"^\[( |x|X)\]\s+(.*)$")


def load_character_config() -> tuple[dict, dict[str, str], Path]:
    """Load characters.json and build tag + alias lookup map."""
    data = json.loads(CHARACTERS_JSON.read_text(encoding="utf-8"))
    tags = data.get("tags", {})
    alias_map: dict[str, str] = {}
    for canonical, info in tags.items():
        alias_map[canonical.lower()] = canonical
        for alias in info.get("aliases", []):
            alias_map[alias.lower()] = canonical

    # Locate CHINO asset directory relative to workspace root (or fallback to skill dir).
    asset_dir_name = data.get("asset_dir", "CHINO")
    workspace_root = SKILL_DIR.parent.parent.parent
    asset_dir = workspace_root / asset_dir_name
    if not asset_dir.is_dir():
        asset_dir = SKILL_DIR / "resources" / asset_dir_name
    return data, alias_map, asset_dir


def resolve_chino_tag(raw_tag: str, config: dict, alias_map: dict[str, str]) -> tuple[str, dict]:
    """Resolve a Chino tag or alias to its canonical tag and metadata."""
    key = alias_map.get(raw_tag.strip().lower(), config.get("default_tag", "concept"))
    tags = config.get("tags", {})
    return key, tags.get(key, next(iter(tags.values())))


def image_src_for_html(
    img_path: Path, html_dir: Path, embed: bool, cache: dict[str, str]
) -> str:
    """Return either a base64 data URI or a relative path from output HTML to image."""
    key = f"{img_path.resolve()}::{embed}"
    if key in cache:
        return cache[key]

    if not img_path.is_file():
        print(f"Warning: character image not found: {img_path}", file=sys.stderr)
        return ""

    if embed:
        raw = img_path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        ext = img_path.suffix.lstrip(".").lower() or "png"
        uri = f"data:image/{ext};base64,{b64}"
    else:
        uri = os.path.relpath(img_path, html_dir).replace("\\", "/")

    cache[key] = uri
    return uri


def slugify(text: str, seen: dict[str, int]) -> str:
    """Create unique URL-safe heading IDs preserving Korean and alphanumeric chars."""
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"[`*_~]", "", clean).strip().lower()
    slug = re.sub(r"[^\w가-힣-]+", "-", clean).strip("-") or "section"
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count}"


def render_inline(text: str, md_dir: Path, html_dir: Path, embed: bool, img_cache: dict[str, str]) -> str:
    """Render inline Markdown (code, math, links, images, emphasis) safely."""
    placeholders: list[str] = []

    def stash(raw_html: str) -> str:
        idx = len(placeholders)
        placeholders.append(raw_html)
        return f"\x00INL{idx}\x00"

    # Protect inline code first.
    def repl_code(m: re.Match[str]) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`\n]+)`", repl_code, text)

    # Protect block math $$...$$ or inline math $...$ inside lines.
    def repl_block_math(m: re.Match[str]) -> str:
        return stash(f'<span class="math-block">$${html.escape(m.group(1))}$$</span>')

    def repl_inline_math(m: re.Match[str]) -> str:
        return stash(f'<span class="math-inline">${html.escape(m.group(1))}$</span>')

    text = re.sub(r"\$\$(.+?)\$\$", repl_block_math, text)
    text = re.sub(r"(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$", repl_inline_math, text)

    # Protect Markdown images ![alt](url).
    def repl_image(m: re.Match[str]) -> str:
        alt = html.escape(m.group(1))
        src = m.group(2).strip()
        if not src.startswith(("http://", "https://", "data:")):
            candidate = (md_dir / src).resolve()
            if candidate.is_file():
                src = image_src_for_html(candidate, html_dir, embed, img_cache)
        return stash(f'<img class="md-img" src="{html.escape(src)}" alt="{alt}" loading="lazy">')

    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+(?:\s+\"[^\"]*\")?)\)", repl_image, text)

    # Protect Markdown links [label](url).
    def repl_link(m: re.Match[str]) -> str:
        label = render_inline(m.group(1), md_dir, html_dir, embed, img_cache)
        href = html.escape(m.group(2).strip())
        target = ' target="_blank" rel="noopener noreferrer"' if href.startswith(("http://", "https://")) else ""
        return stash(f'<a href="{href}"{target}>{label}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    # Escape remaining HTML text (preserving explicit <br> / <u> / <kbd> if used? Keep safe escape + <br>).
    text = text.replace("<br>", "\x00BR\x00").replace("<br/>", "\x00BR\x00").replace("<br />", "\x00BR\x00")
    text = html.escape(text)
    text = text.replace("\x00BR\x00", "<br>")

    # Emphasis & strikethrough.
    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_([^_\n]+?)_(?!\w)", r"<em>\1</em>", text)

    for idx, val in enumerate(placeholders):
        text = text.replace(f"\x00INL{idx}\x00", val)
    return text


def is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return bool(cells) and all(re.match(r"^:?-{3,}:?$", c) for c in cells)


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def parse_alignments(sep_line: str) -> list[str]:
    aligns = []
    for cell in split_table_row(sep_line):
        if cell.startswith(":") and cell.endswith(":"):
            aligns.append("center")
        elif cell.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    return aligns


class MarkdownRenderer:
    """Block-level Markdown parser with Chino callouts, tables, math, and TOC."""

    def __init__(
        self,
        config: dict,
        alias_map: dict[str, str],
        asset_dir: Path,
        md_dir: Path,
        html_dir: Path,
        embed: bool,
    ) -> None:
        self.config = config
        self.alias_map = alias_map
        self.asset_dir = asset_dir
        self.md_dir = md_dir
        self.html_dir = html_dir
        self.embed = embed
        self.img_cache: dict[str, str] = {}
        self.slug_counts: dict[str, int] = {}
        self.toc: list[tuple[int, str, str]] = []
        self.title: str = ""

    def inline(self, text: str) -> str:
        return render_inline(text, self.md_dir, self.html_dir, self.embed, self.img_cache)

    def render_blocks(self, text: str) -> str:
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        out: list[str] = []
        i = 0
        n = len(lines)

        while i < n:
            line = lines[i]

            if not line.strip():
                i += 1
                continue

            # 1. Fenced code block (``` or ~~~)
            fence_match = re.match(r"^\s*(```+|~~~+)\s*([a-zA-Z0-9_+-]*)\s*$", line)
            if fence_match:
                fence = fence_match.group(1)
                lang = fence_match.group(2).strip().lower()
                code_lines: list[str] = []
                i += 1
                while i < n and not re.match(rf"^\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", lines[i]):
                    code_lines.append(lines[i])
                    i += 1
                i += 1  # skip closing fence
                code_body = "\n".join(code_lines)
                if lang == "mermaid":
                    out.append(f'<div class="mermaid-wrap"><pre class="mermaid">{html.escape(code_body)}</pre></div>')
                else:
                    lang_badge = f'<span class="code-lang">{html.escape(lang or "text")}</span>'
                    out.append(
                        f'<div class="code-block"><div class="code-header">{lang_badge}'
                        f'<button class="copy-btn" type="button" onclick="copyCode(this)">복사</button></div>'
                        f'<pre><code class="language-{html.escape(lang or "plaintext")}">{html.escape(code_body)}</code></pre></div>'
                    )
                continue

            # 2. Display math block ($$ ... $$)
            if line.strip().startswith("$$"):
                if line.strip() != "$$" and line.strip().endswith("$$") and len(line.strip()) > 4:
                    math_content = line.strip()[2:-2].strip()
                    out.append(f'<div class="math-display">$$\n{html.escape(math_content)}\n$$</div>')
                    i += 1
                    continue
                math_lines: list[str] = []
                i += 1
                while i < n and not lines[i].strip().endswith("$$"):
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    tail = lines[i].strip()[:-2].strip()
                    if tail:
                        math_lines.append(tail)
                    i += 1
                out.append(f'<div class="math-display">$$\n{html.escape(chr(10).join(math_lines))}\n$$</div>')
                continue

            # 3. Collapsible <details> block
            if line.strip().lower().startswith("<details"):
                details_lines: list[str] = [line]
                i += 1
                while i < n and "</details>" not in lines[i].lower():
                    details_lines.append(lines[i])
                    i += 1
                if i < n:
                    details_lines.append(lines[i])
                    i += 1
                out.append(self._render_details("\n".join(details_lines)))
                continue

            # 4. Heading
            h_match = HEADING_RE.match(line)
            if h_match:
                level = len(h_match.group(1))
                raw_heading = h_match.group(2).strip()
                if level == 1 and not self.title:
                    self.title = re.sub(r"[`*_~]", "", raw_heading)
                hid = slugify(raw_heading, self.slug_counts)
                if level in (2, 3):
                    self.toc.append((level, hid, re.sub(r"[`*_~]", "", raw_heading)))
                out.append(
                    f'<h{level} id="{hid}"><a class="anchor" href="#{hid}">#</a>'
                    f'{self.inline(raw_heading)}</h{level}>'
                )
                i += 1
                continue

            # 5. Horizontal rule
            if HR_RE.match(line):
                out.append("<hr>")
                i += 1
                continue

            # 6. Blockquote / Chino Callout / GitHub Callout
            if line.lstrip().startswith(">"):
                quote_lines: list[str] = []
                while i < n and lines[i].lstrip().startswith(">"):
                    stripped = re.sub(r"^\s*>\s?", "", lines[i])
                    quote_lines.append(stripped)
                    i += 1
                out.append(self._render_blockquote(quote_lines))
                continue

            # 7. GFM Table
            if "|" in line and i + 1 < n and is_table_separator(lines[i + 1]):
                headers = split_table_row(line)
                aligns = parse_alignments(lines[i + 1])
                i += 2
                rows: list[list[str]] = []
                while i < n and "|" in lines[i] and lines[i].strip():
                    rows.append(split_table_row(lines[i]))
                    i += 1
                out.append(self._render_table(headers, aligns, rows))
                continue

            # 8. Lists (unordered / ordered / task)
            if UL_RE.match(line) or OL_RE.match(line):
                list_lines: list[str] = []
                in_details = False
                while i < n:
                    cur = lines[i]
                    if cur.strip().lower().startswith("<details"):
                        in_details = True
                    if in_details:
                        list_lines.append(cur)
                        i += 1
                        if "</details>" in cur.lower():
                            in_details = False
                        continue
                    if UL_RE.match(cur) or OL_RE.match(cur) or (cur.startswith(("  ", "\t")) and cur.strip()):
                        list_lines.append(cur)
                        i += 1
                        continue
                    # Allow single blank line if followed by indented continuation or another list item
                    if not cur.strip() and i + 1 < n and (
                        UL_RE.match(lines[i + 1])
                        or OL_RE.match(lines[i + 1])
                        or (lines[i + 1].startswith(("  ", "\t")) and lines[i + 1].strip())
                    ):
                        list_lines.append(cur)
                        i += 1
                        continue
                    break
                html_list, _ = self._render_list(list_lines, 0, self._indent(list_lines[0]))
                out.append(html_list)
                continue

            # 9. Paragraph (collect until blank line or new block starter)
            para_lines: list[str] = [line.strip()]
            i += 1
            while i < n and lines[i].strip():
                nxt = lines[i]
                if (
                    HEADING_RE.match(nxt)
                    or HR_RE.match(nxt)
                    or nxt.lstrip().startswith(">")
                    or nxt.lstrip().startswith(("```", "~~~", "$$", "<details"))
                    or UL_RE.match(nxt)
                    or OL_RE.match(nxt)
                    or ("|" in nxt and i + 1 < n and is_table_separator(lines[i + 1]))
                ):
                    break
                para_lines.append(nxt.strip())
                i += 1
            out.append(f"<p>{self.inline(' '.join(para_lines))}</p>")

        return "\n".join(out)

    def _render_details(self, block: str) -> str:
        open_attr = " open" if re.match(r"^\s*<details[^>]*\bopen\b", block, re.IGNORECASE) else ""
        summary_match = re.search(r"<summary>(.*?)</summary>", block, re.IGNORECASE | re.DOTALL)
        summary_html = self.inline(summary_match.group(1).strip()) if summary_match else "정답 및 해설 보기"
        body = re.sub(r"^\s*<details[^>]*>", "", block, flags=re.IGNORECASE)
        body = re.sub(r"</details>\s*$", "", body, flags=re.IGNORECASE)
        body = re.sub(r"<summary>.*?</summary>", "", body, flags=re.IGNORECASE | re.DOTALL).strip()
        body_html = self.render_blocks(body) if body else ""
        return (
            f'<details class="quiz-toggle"{open_attr}>'
            f"<summary>{summary_html}</summary>"
            f'<div class="quiz-body">{body_html}</div>'
            f"</details>"
        )

    def _render_blockquote(self, quote_lines: list[str]) -> str:
        if quote_lines:
            first_line = quote_lines[0].strip()

            sticker_match = CHINO_STICKER_RE.match(first_line)
            if sticker_match:
                raw_spec = sticker_match.group(1)
                custom_title = sticker_match.group(2).strip()
                parts = [p.strip() for p in raw_spec.split("|") if p.strip()]
                raw_tag = parts[0] if parts else "cheer"
                align = parts[1].lower() if len(parts) > 1 and parts[1].lower() in ("left", "right") else "right"
                tag, info = resolve_chino_tag(raw_tag, self.config, self.alias_map)

                body_lines = [ln for ln in quote_lines[1:] if not CHINO_IMG_LINE_RE.match(ln)]
                body_md = "\n".join(body_lines).strip()
                body_html = self.render_blocks(body_md) if body_md else ""
                if custom_title and not body_html:
                    body_html = f"<p><strong>{self.inline(custom_title)}</strong></p>"
                elif custom_title:
                    body_html = f'<div class="sticker-title">{self.inline(custom_title)}</div>' + body_html

                img_file = self.asset_dir / info["file"]
                img_src = image_src_for_html(img_file, self.html_dir, self.embed, self.img_cache)
                label = html.escape(info.get("label", tag))
                img_tag = (
                    f'<img class="sticker-img" src="{html.escape(img_src)}" alt="치노 스티커 - {label}" loading="lazy">'
                    if img_src
                    else '<div class="chino-fallback">Chino</div>'
                )
                style = f"--card-accent: {info.get('accent', '#4A7CE8')};"
                return (
                    f'<aside class="chino-sticker-note align-{align}" data-tag="{html.escape(tag)}" style="{style}">'
                    f'  <div class="sticker-pill">'
                    f'    <span class="chino-badge">{label}</span>'
                    f'    <div class="sticker-body">{body_html}</div>'
                    f'  </div>'
                    f'  <div class="sticker-cutout">{img_tag}</div>'
                    f'</aside>'
                )

            chino_match = CHINO_CALLOUT_RE.match(first_line)
            if chino_match:
                raw_spec = chino_match.group(1)
                custom_title = chino_match.group(2).strip()
                parts = [p.strip() for p in raw_spec.split("|") if p.strip()]
                raw_tag = parts[0] if parts else "concept"
                explicit_side = parts[1].lower() if len(parts) > 1 and parts[1].lower() in ("left", "right") else None
                tag, info = resolve_chino_tag(raw_tag, self.config, self.alias_map)
                side = explicit_side or ("right" if tag in ("faq", "cheer", "break", "summary") else "left")

                body_lines = [
                    ln for ln in quote_lines[1:] if not CHINO_IMG_LINE_RE.match(ln)
                ]
                body_md = "\n".join(body_lines).strip()
                body_html = self.render_blocks(body_md) if body_md else ""

                img_file = self.asset_dir / info["file"]
                img_src = image_src_for_html(img_file, self.html_dir, self.embed, self.img_cache)
                label = html.escape(info.get("label", tag))
                title_html = (
                    f'<span class="chino-title">{self.inline(custom_title)}</span>'
                    if custom_title
                    else ""
                )

                img_tag = (
                    f'<img src="{html.escape(img_src)}" alt="치노 - {label}" loading="lazy">'
                    if img_src
                    else '<div class="chino-fallback">Chino</div>'
                )

                style = (
                    f"--card-accent: {info.get('accent', '#4A7CE8')}; "
                    f"--card-bg: {info.get('bg', '#EFF5FF')}; "
                    f"--card-dark-bg: {info.get('dark_bg', '#1B263B')};"
                )
                return (
                    f'<aside class="chino-card side-{side}" data-tag="{html.escape(tag)}" style="{style}">'
                    f'  <div class="chino-avatar">{img_tag}</div>'
                    f'  <div class="chino-bubble">'
                    f'    <div class="chino-meta">'
                    f'      <span class="chino-badge">{label}</span>{title_html}'
                    f'    </div>'
                    f'    <div class="chino-content">{body_html}</div>'
                    f'  </div>'
                    f'</aside>'
                )

            gh_match = GH_CALLOUT_RE.match(quote_lines[0].strip())
            if gh_match:
                kind = gh_match.group(1).upper()
                title = gh_match.group(2).strip() or kind
                body_html = self.render_blocks("\n".join(quote_lines[1:]).strip())
                return (
                    f'<div class="callout callout-{kind.lower()}">'
                    f'<div class="callout-title">{html.escape(title)}</div>'
                    f'<div class="callout-body">{body_html}</div></div>'
                )

        inner = self.render_blocks("\n".join(quote_lines))
        return f"<blockquote>{inner}</blockquote>"

    def _render_table(self, headers: list[str], aligns: list[str], rows: list[list[str]]) -> str:
        ths = []
        for idx, h in enumerate(headers):
            align = aligns[idx] if idx < len(aligns) else "left"
            ths.append(f'<th style="text-align:{align}">{self.inline(h)}</th>')
        trs = []
        for row in rows:
            tds = []
            for idx in range(len(headers)):
                cell = row[idx] if idx < len(row) else ""
                align = aligns[idx] if idx < len(aligns) else "left"
                tds.append(f'<td style="text-align:{align}">{self.inline(cell)}</td>')
            trs.append(f"<tr>{''.join(tds)}</tr>")
        return (
            '<div class="table-wrap"><table>'
            f"<thead><tr>{''.join(ths)}</tr></thead>"
            f"<tbody>{''.join(trs)}</tbody>"
            "</table></div>"
        )

    @staticmethod
    def _indent(line: str) -> int:
        expanded = line.replace("\t", "    ")
        return len(expanded) - len(expanded.lstrip(" "))

    def _render_list(self, lines: list[str], idx: int, base_indent: int) -> tuple[str, int]:
        is_ol = bool(OL_RE.match(lines[idx]))
        tag = "ol" if is_ol else "ul"
        items_html: list[str] = []
        has_task = False

        while idx < len(lines):
            cur = lines[idx]
            if not cur.strip():
                idx += 1
                continue
            cur_indent = self._indent(cur)
            if cur_indent < base_indent:
                break
            if cur_indent > base_indent:
                if cur.strip().lower().startswith("<details"):
                    d_lines = [cur]
                    idx += 1
                    while idx < len(lines) and "</details>" not in d_lines[-1].lower():
                        d_lines.append(lines[idx])
                        idx += 1
                    d_html = self._render_details("\n".join(ln.lstrip() for ln in d_lines))
                    if items_html:
                        items_html[-1] = items_html[-1][:-5] + d_html + "</li>"
                    else:
                        items_html.append(f"<li>{d_html}</li>")
                    continue
                if UL_RE.match(cur) or OL_RE.match(cur):
                    sub_html, next_idx = self._render_list(lines, idx, cur_indent)
                    idx = next_idx if next_idx > idx else idx + 1
                    if items_html:
                        items_html[-1] = items_html[-1][:-5] + sub_html + "</li>"
                    else:
                        items_html.append(f"<li>{sub_html}</li>")
                    continue
                # Indented non-list continuation block (e.g., math or paragraph after blank line)
                cont_lines = [cur.lstrip()]
                idx += 1
                while idx < len(lines) and lines[idx].strip() and self._indent(lines[idx]) > base_indent:
                    if UL_RE.match(lines[idx]) or OL_RE.match(lines[idx]) or lines[idx].strip().lower().startswith("<details"):
                        break
                    cont_lines.append(lines[idx].lstrip())
                    idx += 1
                cont_html = self.render_blocks("\n".join(cont_lines))
                if items_html:
                    items_html[-1] = items_html[-1][:-5] + cont_html + "</li>"
                else:
                    items_html.append(f"<li>{cont_html}</li>")
                continue

            m_ul = UL_RE.match(cur)
            m_ol = OL_RE.match(cur)
            if not (m_ul or m_ol):
                break
            if bool(m_ol) != is_ol:
                break

            content = (m_ol or m_ul).group(2).strip()
            idx += 1
            extra_blocks: list[str] = []

            # Continuation lines indented deeper without list marker
            while idx < len(lines):
                nxt = lines[idx]
                if not nxt.strip():
                    break
                if self._indent(nxt) <= base_indent or UL_RE.match(nxt) or OL_RE.match(nxt):
                    break
                if nxt.strip().lower().startswith("<details"):
                    d_lines = [nxt]
                    idx += 1
                    while idx < len(lines) and "</details>" not in d_lines[-1].lower():
                        d_lines.append(lines[idx])
                        idx += 1
                    extra_blocks.append(self._render_details("\n".join(ln.lstrip() for ln in d_lines)))
                    continue
                content += " " + nxt.strip()
                idx += 1

            t_match = TASK_RE.match(content)
            if t_match:
                has_task = True
                checked = " checked" if t_match.group(1).lower() == "x" else ""
                item_body = (
                    f'<label class="task-item"><input type="checkbox" disabled{checked}> '
                    f'<span>{self.inline(t_match.group(2))}</span></label>'
                )
            else:
                item_body = self.inline(content)

            items_html.append(f"<li>{item_body}{''.join(extra_blocks)}</li>")

        cls = ' class="task-list"' if has_task else ""
        return f"<{tag}{cls}>{''.join(items_html)}</{tag}>", idx


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__TITLE__</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <style>
    :root {
      --bg: #f7f9fc;
      --surface: #ffffff;
      --surface-2: #f0f4fa;
      --text: #1e293b;
      --text-muted: #5b6b82;
      --border: #dce4f0;
      --accent: #4a7ce8;
      --accent-soft: #eaf1ff;
      --code-bg: #1e2433;
      --code-text: #e6edf7;
      --inline-code-bg: #edf2fa;
      --inline-code-text: #c7254e;
      --shadow: 0 8px 24px rgba(28, 52, 92, 0.06);
    }
    html[data-theme="dark"] {
      --bg: #0f141d;
      --surface: #171e2b;
      --surface-2: #1e2738;
      --text: #e5ecf6;
      --text-muted: #98a7be;
      --border: #2a3548;
      --accent: #7aa7ff;
      --accent-soft: #1c2942;
      --code-bg: #0b0f17;
      --code-text: #e6edf7;
      --inline-code-bg: #263147;
      --inline-code-text: #ff8fb1;
      --shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: "Pretendard", "SUIT", "Noto Sans KR", "Malgun Gothic", -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.72;
      font-size: 16px;
    }
    #progress-bar {
      position: fixed; top: 0; left: 0; height: 3px; width: 0%;
      background: linear-gradient(90deg, #4a7ce8, #7aa7ff, #38bdf8);
      z-index: 1000; transition: width 0.08s linear;
    }
    .topbar {
      position: sticky; top: 0; z-index: 900;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding: 10px 24px;
      background: color-mix(in srgb, var(--surface) 88%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
    }
    .topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .brand-pill {
      font-size: 12px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
      background: var(--accent-soft); color: var(--accent); white-space: nowrap;
    }
    .topbar-title {
      font-size: 14px; font-weight: 600; color: var(--text-muted);
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .topbar-actions { display: flex; gap: 8px; flex-shrink: 0; }
    .tool-btn {
      border: 1px solid var(--border); background: var(--surface); color: var(--text);
      padding: 6px 12px; border-radius: 8px; font-size: 13px; font-weight: 600;
      cursor: pointer; transition: 0.15s ease;
    }
    .tool-btn:hover { border-color: var(--accent); color: var(--accent); }
    .layout {
      max-width: 1240px; margin: 0 auto; padding: 28px 20px 64px;
      display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 28px;
      align-items: start;
    }
    .toc {
      position: sticky; top: 68px;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; padding: 16px; box-shadow: var(--shadow);
      max-height: calc(100vh - 96px); overflow-y: auto;
    }
    .toc-header {
      font-size: 12px; font-weight: 800; letter-spacing: 0.06em;
      text-transform: uppercase; color: var(--text-muted); margin-bottom: 10px;
    }
    .toc ul { list-style: none; padding: 0; margin: 0; }
    .toc li { margin: 2px 0; }
    .toc a {
      display: block; padding: 5px 8px; border-radius: 7px;
      color: var(--text-muted); text-decoration: none; font-size: 13.5px; line-height: 1.4;
      border-left: 2px solid transparent; transition: 0.15s ease;
    }
    .toc a.lvl-3 { padding-left: 18px; font-size: 12.8px; }
    .toc a:hover, .toc a.active {
      color: var(--accent); background: var(--accent-soft); border-left-color: var(--accent); font-weight: 600;
    }
    .note-paper {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 20px; padding: 38px 44px; box-shadow: var(--shadow);
      min-width: 0;
    }
    .note-paper h1 {
      font-size: 2rem; line-height: 1.3; margin: 0 0 18px;
      padding-bottom: 14px; border-bottom: 2px solid var(--border);
    }
    .note-paper h2 {
      font-size: 1.42rem; margin: 34px 0 12px; padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
    }
    .note-paper h3 { font-size: 1.15rem; margin: 24px 0 8px; color: var(--accent); }
    .note-paper h1, .note-paper h2, .note-paper h3, .note-paper h4 { scroll-margin-top: 76px; }
    .anchor {
      opacity: 0; margin-right: 6px; text-decoration: none; color: var(--accent); font-weight: 500;
    }
    h1:hover .anchor, h2:hover .anchor, h3:hover .anchor { opacity: 0.7; }
    p { margin: 0 0 14px; }
    strong { color: color-mix(in srgb, var(--text) 92%, var(--accent)); }
    code {
      font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
      font-size: 0.88em; padding: 2px 6px; border-radius: 6px;
      background: var(--inline-code-bg); color: var(--inline-code-text);
    }
    .code-block {
      margin: 16px 0 20px; border-radius: 12px; overflow: hidden;
      background: var(--code-bg); border: 1px solid #2b354a;
    }
    .code-header {
      display: flex; justify-content: space-between; align-items: center;
      padding: 6px 14px; background: rgba(255, 255, 255, 0.04); border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    .code-lang { font-size: 11.5px; font-weight: 700; color: #9ab0d1; text-transform: uppercase; }
    .copy-btn {
      border: 1px solid rgba(255, 255, 255, 0.18); background: transparent; color: #d6e2f5;
      font-size: 11.5px; padding: 2px 9px; border-radius: 6px; cursor: pointer;
    }
    .copy-btn:hover { background: rgba(255, 255, 255, 0.1); }
    .code-block pre { margin: 0; padding: 14px 16px; overflow-x: auto; }
    .code-block pre code {
      background: none; color: var(--code-text); padding: 0; font-size: 0.9rem; line-height: 1.55;
    }
    /* Chino Die-Cut Sticker Overhang Card */
    .chino-card {
      position: relative;
      margin: 28px 0 26px;
      padding: 16px 20px 16px 116px;
      border-radius: 18px;
      background: var(--card-bg);
      border: 1.5px solid color-mix(in srgb, var(--card-accent) 28%, transparent);
      border-left: 5px solid var(--card-accent);
      break-inside: avoid;
    }
    .chino-card.side-right {
      padding: 16px 116px 16px 20px;
      border-left: 1.5px solid color-mix(in srgb, var(--card-accent) 28%, transparent);
      border-right: 5px solid var(--card-accent);
    }
    html[data-theme="dark"] .chino-card { background: var(--card-dark-bg); }
    .chino-avatar {
      position: absolute;
      left: -18px;
      top: -18px;
      width: 120px;
      height: 120px;
      pointer-events: auto;
      z-index: 2;
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
      transform: rotate(-3.5deg);
    }
    .chino-card.side-right .chino-avatar {
      left: auto;
      right: -16px;
      top: -18px;
      transform: rotate(3.5deg);
    }
    .chino-card:hover .chino-avatar {
      transform: rotate(0deg) scale(1.06);
    }
    .chino-avatar img, .sticker-cutout img, #mascot-img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
      filter:
        drop-shadow(2px 0 0 rgba(255, 255, 255, 0.96))
        drop-shadow(-2px 0 0 rgba(255, 255, 255, 0.96))
        drop-shadow(0 2px 0 rgba(255, 255, 255, 0.96))
        drop-shadow(0 -2px 0 rgba(255, 255, 255, 0.96))
        drop-shadow(0 8px 14px rgba(15, 23, 42, 0.22));
    }
    .chino-fallback {
      width: 84px; height: 84px; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-weight: 800; font-size: 14px; color: #fff;
      background: var(--card-accent, var(--accent));
      box-shadow: 0 6px 14px rgba(15, 23, 42, 0.16);
    }
    .chino-bubble {
      position: relative;
      background: var(--surface);
      border-radius: 14px;
      padding: 13px 16px;
      border: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
    }
    .chino-bubble::before {
      content: "";
      position: absolute;
      left: -8px;
      top: 22px;
      width: 14px;
      height: 14px;
      background: var(--surface);
      border-left: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      border-bottom: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      transform: rotate(45deg);
    }
    .chino-card.side-right .chino-bubble::before {
      left: auto;
      right: -8px;
      border-left: none;
      border-bottom: none;
      border-right: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      border-top: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
    }
    .chino-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 6px; }
    .chino-badge {
      font-size: 11.5px; font-weight: 800; padding: 2px 9px; border-radius: 999px;
      background: var(--card-accent); color: #ffffff; letter-spacing: 0.02em;
    }
    .chino-title { font-weight: 700; font-size: 15px; color: var(--text); }
    .chino-content > *:last-child { margin-bottom: 0; }

    /* Boxless Free Margin / Corner Sticker */
    .chino-sticker-note {
      display: flex;
      align-items: flex-end;
      justify-content: flex-end;
      gap: 10px;
      margin: 22px 0;
      break-inside: avoid;
    }
    .chino-sticker-note.align-left {
      flex-direction: row-reverse;
      justify-content: flex-end;
    }
    .sticker-cutout {
      width: 112px;
      height: 112px;
      flex-shrink: 0;
      transform: rotate(4deg);
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .chino-sticker-note.align-left .sticker-cutout {
      transform: rotate(-4deg);
    }
    .chino-sticker-note:hover .sticker-cutout {
      transform: rotate(0deg) scale(1.08);
    }
    .sticker-pill {
      position: relative;
      max-width: 440px;
      padding: 11px 15px;
      border-radius: 16px;
      background: var(--surface-2);
      border: 1.5px dashed color-mix(in srgb, var(--card-accent) 55%, var(--border));
      box-shadow: 0 6px 16px rgba(15, 23, 42, 0.08);
      transform: rotate(-0.8deg);
    }
    .chino-sticker-note.align-left .sticker-pill {
      transform: rotate(0.8deg);
    }
    .sticker-title {
      font-weight: 700;
      font-size: 14px;
      margin: 4px 0 2px;
      color: var(--text);
    }
    .sticker-body { font-size: 14.5px; margin-top: 4px; }
    .sticker-body > *:last-child { margin-bottom: 0; }

    /* Floating Scroll-Reactive Mascot Sticker */
    #chino-mascot {
      position: fixed;
      right: 22px;
      bottom: 18px;
      z-index: 850;
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 6px;
      pointer-events: none;
    }
    #chino-mascot.hidden { display: none; }
    .mascot-bubble {
      pointer-events: auto;
      position: relative;
      max-width: 220px;
      background: var(--surface);
      color: var(--text);
      border: 1.5px solid color-mix(in srgb, var(--accent) 45%, var(--border));
      border-radius: 14px;
      padding: 8px 24px 8px 12px;
      font-size: 12.5px;
      line-height: 1.45;
      box-shadow: var(--shadow);
    }
    .mascot-close {
      position: absolute;
      top: 4px;
      right: 6px;
      border: none;
      background: transparent;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 14px;
      line-height: 1;
      padding: 2px;
    }
    .mascot-close:hover { color: var(--text); }
    .mascot-mood {
      display: inline-block;
      font-size: 10.5px;
      font-weight: 800;
      color: var(--accent);
      margin-bottom: 2px;
    }
    .mascot-btn {
      pointer-events: auto;
      width: 92px;
      height: 92px;
      padding: 0;
      border: none;
      background: transparent;
      cursor: pointer;
      transform: rotate(-3deg);
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .mascot-btn:hover { transform: rotate(2deg) scale(1.08); }
    .callout {
      margin: 16px 0; padding: 14px 16px; border-radius: 12px;
      background: var(--surface-2); border-left: 4px solid var(--accent);
    }
    .callout-title { font-weight: 700; margin-bottom: 4px; }
    blockquote {
      margin: 16px 0; padding: 10px 16px; border-left: 4px solid var(--border);
      background: var(--surface-2); border-radius: 0 10px 10px 0; color: var(--text-muted);
    }
    blockquote > *:last-child { margin-bottom: 0; }
    .table-wrap { overflow-x: auto; margin: 16px 0 20px; border-radius: 12px; border: 1px solid var(--border); }
    table { width: 100%; border-collapse: collapse; font-size: 14.5px; }
    th, td { padding: 10px 14px; border-bottom: 1px solid var(--border); }
    thead th { background: var(--surface-2); font-weight: 700; }
    tbody tr:last-child td { border-bottom: none; }
    tbody tr:hover { background: color-mix(in srgb, var(--accent-soft) 40%, transparent); }
    ul, ol { margin: 8px 0 16px; padding-left: 24px; }
    li { margin: 5px 0; }
    ul.task-list { list-style: none; padding-left: 4px; }
    .task-item { display: inline-flex; align-items: baseline; gap: 8px; }
    .quiz-toggle {
      margin: 10px 0 14px; border: 1px solid var(--border); border-radius: 10px;
      background: var(--surface-2); padding: 8px 14px;
    }
    .quiz-toggle summary {
      cursor: pointer; font-weight: 700; color: var(--accent); user-select: none;
    }
    .quiz-body { margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--border); }
    .quiz-body > *:last-child { margin-bottom: 0; }
    .mermaid-wrap {
      margin: 18px 0; padding: 16px; border-radius: 12px;
      background: var(--surface-2); border: 1px solid var(--border);
      overflow-x: auto; text-align: center;
    }
    .md-img { max-width: 100%; border-radius: 10px; border: 1px solid var(--border); }
    hr { border: none; border-top: 1px solid var(--border); margin: 28px 0; }
    @media (max-width: 920px) {
      .layout { grid-template-columns: 1fr; padding: 16px 12px 48px; }
      .toc { position: static; max-height: none; }
      .note-paper { padding: 24px 18px; border-radius: 14px; }
    }
    @media (max-width: 620px) {
      .chino-card, .chino-card.side-right {
        padding: 58px 14px 14px 14px;
        margin-top: 38px;
      }
      .chino-avatar, .chino-card.side-right .chino-avatar {
        width: 82px;
        height: 82px;
        left: 12px;
        right: auto;
        top: -28px;
      }
      .chino-bubble::before, .chino-card.side-right .chino-bubble::before { display: none; }
      .chino-sticker-note, .chino-sticker-note.align-left {
        flex-direction: column;
        align-items: flex-end;
      }
      .sticker-cutout { width: 84px; height: 84px; }
      #chino-mascot { right: 10px; bottom: 10px; }
      .mascot-btn { width: 72px; height: 72px; }
      .mascot-bubble { display: none; }
    }
    @media print {
      #progress-bar, .topbar, .toc, .copy-btn, #chino-mascot { display: none !important; }
      body { background: #fff; color: #000; }
      .layout { display: block; padding: 0; }
      .note-paper { border: none; box-shadow: none; padding: 0; }
      details.quiz-toggle { break-inside: avoid; }
    }
  </style>
</head>
<body>
  <div id="progress-bar"></div>
  <header class="topbar">
    <div class="topbar-left">
      <span class="brand-pill">Chino Study Note</span>
      <span class="topbar-title">__TITLE__</span>
    </div>
    <div class="topbar-actions">
      <button class="tool-btn" type="button" onclick="toggleMascot()" id="mascot-toggle-btn">치노 스티커 OFF</button>
      <button class="tool-btn" type="button" onclick="toggleAllQuizzes()">퀴즈 전체 열기/닫기</button>
      <button class="tool-btn" type="button" onclick="toggleTheme()" id="theme-btn">다크 모드</button>
      <button class="tool-btn" type="button" onclick="window.print()">PDF 인쇄</button>
    </div>
  </header>

  <div class="layout">
    <aside class="toc" aria-label="목차">
      <div class="toc-header">목차 (Contents)</div>
      <ul>__TOC_ITEMS__</ul>
    </aside>
    <main class="note-paper">
      __BODY__
    </main>
  </div>

  <div id="chino-mascot" aria-live="polite">
    <div class="mascot-bubble" id="mascot-bubble">
      <button class="mascot-close" type="button" onclick="toggleMascot()" title="플로팅 치노 숨기기">×</button>
      <div class="mascot-mood" id="mascot-mood">수업 안내</div>
      <div id="mascot-msg">차근차근 같이 살펴볼까요?</div>
    </div>
    <button class="mascot-btn" type="button" onclick="cycleMascotLine()" title="클릭하면 치노의 한마디가 바뀌어요">
      <img id="mascot-img" src="" alt="플로팅 치노 스티커">
    </button>
  </div>

  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body,{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}]});"></script>
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    window.__mermaid = mermaid;
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    mermaid.initialize({ startOnLoad: true, theme: isDark ? 'dark' : 'default' });
  </script>
  <script>
    const root = document.documentElement;
    const savedTheme = localStorage.getItem('chino-note-theme') || 'light';
    root.setAttribute('data-theme', savedTheme);
    document.getElementById('theme-btn').textContent = savedTheme === 'dark' ? '라이트 모드' : '다크 모드';

    function toggleTheme() {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('chino-note-theme', next);
      document.getElementById('theme-btn').textContent = next === 'dark' ? '라이트 모드' : '다크 모드';
    }

    function toggleAllQuizzes() {
      const items = [...document.querySelectorAll('details.quiz-toggle')];
      if (!items.length) return;
      const shouldOpen = items.some(d => !d.open);
      items.forEach(d => { d.open = shouldOpen; });
    }

    function copyCode(btn) {
      const code = btn.closest('.code-block').querySelector('code').innerText;
      navigator.clipboard.writeText(code).then(() => {
        const prev = btn.textContent;
        btn.textContent = '복사됨!';
        setTimeout(() => { btn.textContent = prev; }, 1200);
      });
    }

    const mascotMap = __MASCOT_DATA__;
    const mascotEl = document.getElementById('chino-mascot');
    const mascotImg = document.getElementById('mascot-img');
    const mascotMood = document.getElementById('mascot-mood');
    const mascotMsg = document.getElementById('mascot-msg');
    const mascotBtn = document.getElementById('mascot-toggle-btn');
    const mascotOrder = Object.keys(mascotMap);
    let currentMascotTag = '';

    function applyMascot(tag, customLine) {
      const info = mascotMap[tag] || mascotMap.explain || Object.values(mascotMap)[0];
      if (!info) return;
      if (currentMascotTag !== tag) {
        currentMascotTag = tag;
        if (info.src) mascotImg.src = info.src;
        mascotMood.textContent = info.label || tag;
      }
      mascotMsg.textContent = customLine || info.line || '';
    }

    function updateMascotVisibility(hidden) {
      mascotEl.classList.toggle('hidden', hidden);
      mascotBtn.textContent = hidden ? '치노 스티커 ON' : '치노 스티커 OFF';
    }

    const savedMascotHidden = localStorage.getItem('chino-mascot-hidden') === '1';
    updateMascotVisibility(savedMascotHidden);
    applyMascot('explain');

    function toggleMascot() {
      const nextHidden = !mascotEl.classList.contains('hidden');
      localStorage.setItem('chino-mascot-hidden', nextHidden ? '1' : '0');
      updateMascotVisibility(nextHidden);
    }

    function cycleMascotLine() {
      if (!mascotOrder.length) return;
      const idx = mascotOrder.indexOf(currentMascotTag);
      const nextTag = mascotOrder[(idx + 1) % mascotOrder.length];
      applyMascot(nextTag);
    }

    function syncMascotOnScroll(pct) {
      const mid = window.innerHeight * 0.48;
      const cards = [...document.querySelectorAll('.chino-card, .chino-sticker-note')];
      let nearest = null;
      let bestDist = Infinity;
      for (const el of cards) {
        const r = el.getBoundingClientRect();
        if (r.bottom > 70 && r.top < window.innerHeight - 40) {
          const dist = Math.abs((r.top + r.bottom) / 2 - mid);
          if (dist < bestDist) { bestDist = dist; nearest = el; }
        }
      }
      if (nearest && nearest.dataset.tag && mascotMap[nearest.dataset.tag]) {
        applyMascot(nearest.dataset.tag);
        return;
      }
      const quizVisible = [...document.querySelectorAll('details.quiz-toggle')].some(el => {
        const r = el.getBoundingClientRect();
        return r.bottom > 80 && r.top < window.innerHeight - 40;
      });
      if (quizVisible) { applyMascot('quiz'); return; }
      if (pct < 12) applyMascot('explain');
      else if (pct > 86) applyMascot('summary');
      else applyMascot('concept');
    }

    window.addEventListener('scroll', () => {
      const doc = document.documentElement;
      const max = doc.scrollHeight - doc.clientHeight;
      const pct = max > 0 ? (window.scrollY / max) * 100 : 0;
      document.getElementById('progress-bar').style.width = pct + '%';
      syncMascotOnScroll(pct);
    });

    const tocLinks = [...document.querySelectorAll('.toc a')];
    const headings = tocLinks.map(a => document.getElementById(a.getAttribute('href').slice(1))).filter(Boolean);
    if (headings.length) {
      const obs = new IntersectionObserver(entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            tocLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + entry.target.id));
          }
        });
      }, { rootMargin: '-20% 0px -70% 0px' });
      headings.forEach(h => obs.observe(h));
    }
  </script>
</body>
</html>
"""


def convert_markdown_file(md_path: Path, out_path: Path | None = None, embed: bool = False) -> Path:
    """Convert a Markdown file to an HTML file and return the output path."""
    out_path = out_path or md_path.with_suffix(".html")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    config, alias_map, asset_dir = load_character_config()
    renderer = MarkdownRenderer(
        config=config,
        alias_map=alias_map,
        asset_dir=asset_dir,
        md_dir=md_path.resolve().parent,
        html_dir=out_path.resolve().parent,
        embed=embed,
    )

    raw_md = md_path.read_text(encoding="utf-8")
    body_html = renderer.render_blocks(raw_md)
    title = renderer.title or md_path.stem

    if renderer.toc:
        toc_items = "\n".join(
            f'<li><a class="lvl-{lvl}" href="#{hid}">{html.escape(label)}</a></li>'
            for lvl, hid, label in renderer.toc
        )
    else:
        toc_items = '<li><span style="font-size:13px;color:var(--text-muted)">목차 없음</span></li>'

    mascot_data: dict[str, dict[str, str]] = {}
    for tag, info in config.get("tags", {}).items():
        img_src = image_src_for_html(
            asset_dir / info["file"], out_path.resolve().parent, embed, renderer.img_cache
        )
        mascot_data[tag] = {
            "src": img_src,
            "label": info.get("label", tag),
            "line": info.get("sample_line", ""),
        }

    final_html = (
        HTML_TEMPLATE.replace("__TITLE__", html.escape(title))
        .replace("__TOC_ITEMS__", toc_items)
        .replace("__BODY__", body_html)
        .replace("__MASCOT_DATA__", json.dumps(mascot_data, ensure_ascii=False))
    )
    out_path.write_text(final_html, encoding="utf-8")
    return out_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Convert Chino-tagged Markdown to HTML.")
    parser.add_argument("md_path", help="Path to the input Markdown file.")
    parser.add_argument("--out", "-o", help="Optional output HTML file path.")
    parser.add_argument("--embed", action="store_true", help="Embed character PNGs as base64 data URIs.")
    args = parser.parse_args()

    md_path = Path(args.md_path)
    if not md_path.is_file():
        print(f"Error: Markdown file not found: {md_path}", file=sys.stderr)
        return 1

    out_path = Path(args.out) if args.out else None
    result = convert_markdown_file(md_path, out_path, embed=args.embed)
    print(f"Generated HTML study note: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
