"""Compile multiple Chino-tagged Markdown chapters into one unified HTML book."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from md_to_html import (  # noqa: E402
    MarkdownRenderer,
    image_src_for_html,
    load_character_config,
)

BOOK_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BOOK_TITLE__</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <style>
    :root {
      --bg: #f4f7fb;
      --surface: #ffffff;
      --surface-2: #eef3fa;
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
      --bg: #0e131c;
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
      padding: 10px 22px;
      background: color-mix(in srgb, var(--surface) 90%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
    }
    .topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .brand-pill {
      font-size: 12px; font-weight: 800; padding: 3px 10px; border-radius: 999px;
      background: var(--accent-soft); color: var(--accent); white-space: nowrap;
    }
    .topbar-title {
      font-size: 14px; font-weight: 700; color: var(--text);
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .topbar-actions { display: flex; flex-wrap: wrap; gap: 6px; flex-shrink: 0; }
    .tool-btn {
      border: 1px solid var(--border); background: var(--surface); color: var(--text);
      padding: 6px 11px; border-radius: 8px; font-size: 12.5px; font-weight: 600;
      cursor: pointer; transition: 0.15s ease;
    }
    .tool-btn:hover { border-color: var(--accent); color: var(--accent); }
    .mobile-nav-btn { display: none; }

    .layout {
      max-width: 1340px; margin: 0 auto; padding: 24px 20px 72px;
      display: grid; grid-template-columns: 295px minmax(0, 1fr); gap: 26px;
      align-items: start;
    }
    .sidebar {
      position: sticky; top: 66px;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; padding: 14px; box-shadow: var(--shadow);
      max-height: calc(100vh - 88px); overflow-y: auto;
      display: flex; flex-direction: column; gap: 14px;
    }
    .nav-search {
      width: 100%; padding: 8px 11px; border-radius: 9px;
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      font-size: 13px; outline: none;
    }
    .nav-search:focus { border-color: var(--accent); }
    .nav-group-title {
      font-size: 11.5px; font-weight: 800; letter-spacing: 0.04em;
      color: var(--accent); margin: 10px 4px 5px;
      text-transform: uppercase;
    }
    .chapter-list { list-style: none; padding: 0; margin: 0; }
    .chapter-btn {
      width: 100%; text-align: left; border: none; background: transparent;
      color: var(--text-muted); padding: 7px 10px; border-radius: 8px;
      font-size: 13.5px; font-weight: 500; cursor: pointer;
      display: flex; align-items: center; gap: 8px; transition: 0.14s ease;
    }
    .chapter-btn:hover { background: var(--surface-2); color: var(--text); }
    .chapter-btn.active {
      background: var(--accent-soft); color: var(--accent); font-weight: 700;
    }
    .sec-code {
      font-size: 11px; font-weight: 800; padding: 1px 6px; border-radius: 6px;
      background: var(--surface-2); color: var(--text-muted); flex-shrink: 0;
    }
    .chapter-btn.active .sec-code {
      background: var(--accent); color: #fff;
    }
    .toc-box {
      border-top: 1px solid var(--border); padding-top: 10px;
    }
    .toc-header {
      font-size: 11.5px; font-weight: 800; letter-spacing: 0.05em;
      color: var(--text-muted); margin-bottom: 6px; padding-left: 4px;
    }
    .toc-list { list-style: none; padding: 0; margin: 0; }
    .toc-list a {
      display: block; padding: 4px 8px; border-radius: 6px;
      color: var(--text-muted); text-decoration: none; font-size: 12.8px; line-height: 1.4;
      border-left: 2px solid transparent;
    }
    .toc-list a.lvl-3 { padding-left: 16px; font-size: 12.2px; }
    .toc-list a:hover, .toc-list a.active {
      color: var(--accent); background: var(--accent-soft); border-left-color: var(--accent); font-weight: 600;
    }

    .note-paper {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 20px; padding: 36px 44px; box-shadow: var(--shadow);
      min-width: 0;
    }
    .chapter-pane { display: none; }
    .chapter-pane.active { display: block; animation: fadeIn 0.16s ease-out; }
    @keyframes fadeIn { from { opacity: 0.4; transform: translateY(4px); } to { opacity: 1; transform: none; } }

    .note-paper h1 {
      font-size: 1.95rem; line-height: 1.3; margin: 0 0 18px;
      padding-bottom: 14px; border-bottom: 2px solid var(--border);
    }
    .note-paper h2 {
      font-size: 1.4rem; margin: 32px 0 12px; padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
    }
    .note-paper h3 { font-size: 1.14rem; margin: 22px 0 8px; color: var(--accent); }
    .note-paper h1, .note-paper h2, .note-paper h3, .note-paper h4 { scroll-margin-top: 76px; }
    .anchor { opacity: 0; margin-right: 6px; text-decoration: none; color: var(--accent); font-weight: 500; }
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
      position: absolute; left: -18px; top: -18px; width: 120px; height: 120px;
      z-index: 2; transform: rotate(-3.5deg);
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .chino-card.side-right .chino-avatar { left: auto; right: -16px; top: -18px; transform: rotate(3.5deg); }
    .chino-card:hover .chino-avatar { transform: rotate(0deg) scale(1.06); }
    .chino-avatar img, .sticker-cutout img, #mascot-img {
      width: 100%; height: 100%; object-fit: contain; display: block;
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
      position: relative; background: var(--surface); border-radius: 14px;
      padding: 13px 16px; border: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
    }
    .chino-bubble::before {
      content: ""; position: absolute; left: -8px; top: 22px; width: 14px; height: 14px;
      background: var(--surface);
      border-left: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      border-bottom: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      transform: rotate(45deg);
    }
    .chino-card.side-right .chino-bubble::before {
      left: auto; right: -8px; border-left: none; border-bottom: none;
      border-right: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
      border-top: 1px solid color-mix(in srgb, var(--card-accent) 22%, var(--border));
    }
    .chino-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 6px; }
    .chino-badge {
      font-size: 11.5px; font-weight: 800; padding: 2px 9px; border-radius: 999px;
      background: var(--card-accent); color: #ffffff;
    }
    .chino-title { font-weight: 700; font-size: 15px; color: var(--text); }
    .chino-content > *:last-child { margin-bottom: 0; }

    /* Boxless Free Margin Sticker */
    .chino-sticker-note {
      display: flex; align-items: flex-end; justify-content: flex-end; gap: 10px;
      margin: 22px 0; break-inside: avoid;
    }
    .chino-sticker-note.align-left { flex-direction: row-reverse; justify-content: flex-end; }
    .sticker-cutout {
      width: 112px; height: 112px; flex-shrink: 0; transform: rotate(4deg);
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .chino-sticker-note.align-left .sticker-cutout { transform: rotate(-4deg); }
    .chino-sticker-note:hover .sticker-cutout { transform: rotate(0deg) scale(1.08); }
    .sticker-pill {
      position: relative; max-width: 460px; padding: 11px 15px; border-radius: 16px;
      background: var(--surface-2);
      border: 1.5px dashed color-mix(in srgb, var(--card-accent) 55%, var(--border));
      box-shadow: 0 6px 16px rgba(15, 23, 42, 0.08);
      transform: rotate(-0.8deg);
    }
    .chino-sticker-note.align-left .sticker-pill { transform: rotate(0.8deg); }
    .sticker-title { font-weight: 700; font-size: 14px; margin: 4px 0 2px; color: var(--text); }
    .sticker-body { font-size: 14.5px; margin-top: 4px; }
    .sticker-body > *:last-child { margin-bottom: 0; }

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
    .quiz-toggle summary { cursor: pointer; font-weight: 700; color: var(--accent); user-select: none; }
    .quiz-body { margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--border); }
    .quiz-body > *:last-child { margin-bottom: 0; }
    .mermaid-wrap {
      margin: 18px 0; padding: 16px; border-radius: 12px;
      background: var(--surface-2); border: 1px solid var(--border);
      overflow-x: auto; text-align: center;
    }
    .math-display { overflow-x: auto; padding: 4px 0; }
    .md-img { max-width: 100%; border-radius: 10px; border: 1px solid var(--border); }
    hr { border: none; border-top: 1px solid var(--border); margin: 28px 0; }

    .chapter-pager {
      margin-top: 38px; padding-top: 20px; border-top: 1.5px solid var(--border);
      display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }
    .pager-btn {
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      padding: 10px 16px; border-radius: 12px; font-size: 13.5px; font-weight: 700;
      cursor: pointer; transition: 0.15s ease;
    }
    .pager-btn:hover { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
    .pager-btn:disabled { opacity: 0.4; cursor: default; }

    /* Floating Mascot */
    #chino-mascot {
      position: fixed; right: 22px; bottom: 18px; z-index: 850;
      display: flex; flex-direction: column; align-items: flex-end; gap: 6px;
      pointer-events: none;
    }
    #chino-mascot.hidden { display: none; }
    .mascot-bubble {
      pointer-events: auto; position: relative; max-width: 220px;
      background: var(--surface); color: var(--text);
      border: 1.5px solid color-mix(in srgb, var(--accent) 45%, var(--border));
      border-radius: 14px; padding: 8px 24px 8px 12px;
      font-size: 12.5px; line-height: 1.45; box-shadow: var(--shadow);
    }
    .mascot-close {
      position: absolute; top: 4px; right: 6px; border: none; background: transparent;
      color: var(--text-muted); cursor: pointer; font-size: 14px; line-height: 1; padding: 2px;
    }
    .mascot-mood { display: inline-block; font-size: 10.5px; font-weight: 800; color: var(--accent); margin-bottom: 2px; }
    .mascot-btn {
      pointer-events: auto; width: 92px; height: 92px; padding: 0; border: none;
      background: transparent; cursor: pointer; transform: rotate(-3deg);
      transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .mascot-btn:hover { transform: rotate(2deg) scale(1.08); }

    @media (max-width: 960px) {
      .layout { grid-template-columns: 1fr; padding: 16px 12px 64px; }
      .mobile-nav-btn { display: inline-block; }
      .sidebar { position: static; max-height: none; }
      .sidebar.collapsed { display: none; }
      .note-paper { padding: 24px 18px; border-radius: 14px; }
    }
    @media (max-width: 620px) {
      .chino-card, .chino-card.side-right { padding: 58px 14px 14px 14px; margin-top: 38px; }
      .chino-avatar, .chino-card.side-right .chino-avatar { width: 82px; height: 82px; left: 12px; right: auto; top: -28px; }
      .chino-bubble::before, .chino-card.side-right .chino-bubble::before { display: none; }
      .chino-sticker-note, .chino-sticker-note.align-left { flex-direction: column; align-items: flex-end; }
      .sticker-cutout { width: 84px; height: 84px; }
      #chino-mascot { right: 10px; bottom: 10px; }
      .mascot-btn { width: 72px; height: 72px; }
      .mascot-bubble { display: none; }
    }
    @media print {
      #progress-bar, .topbar, .sidebar, .copy-btn, .chapter-pager, #chino-mascot { display: none !important; }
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
      <button class="tool-btn mobile-nav-btn" type="button" onclick="toggleSidebar()">목차/단원</button>
      <span class="brand-pill" id="active-sec-pill">CH 1~3</span>
      <span class="topbar-title">__BOOK_TITLE__</span>
    </div>
    <div class="topbar-actions">
      <button class="tool-btn" type="button" onclick="toggleMascot()" id="mascot-toggle-btn">치노 스티커 OFF</button>
      <button class="tool-btn" type="button" onclick="toggleAllQuizzes()">퀴즈 전체 열기/닫기</button>
      <button class="tool-btn" type="button" onclick="toggleTheme()" id="theme-btn">다크 모드</button>
      <button class="tool-btn" type="button" onclick="window.print()">현재 단원 인쇄</button>
    </div>
  </header>

  <div class="layout">
    <aside class="sidebar" id="sidebar" aria-label="챕터 및 단원 네비게이션">
      <input class="nav-search" id="nav-search" type="search" placeholder="단원 검색 (예: 론스키안, 완전, IVP)..." oninput="filterChapters(this.value)">
      <div id="chapter-nav">
        __NAV_GROUPS__
      </div>
      <div class="toc-box">
        <div class="toc-header">현재 단원 목차</div>
        <ul class="toc-list" id="toc-list"></ul>
      </div>
    </aside>

    <main class="note-paper">
      __CHAPTER_PANES__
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
    mermaid.initialize({ startOnLoad: false, theme: isDark ? 'dark' : 'default' });
    window.renderVisibleMermaid();
  </script>
  <script>
    const tocBySection = __TOC_BY_SECTION__;
    const sectionOrder = __SECTION_ORDER__;
    const mascotMap = __MASCOT_DATA__;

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

    function toggleSidebar() {
      document.getElementById('sidebar').classList.toggle('collapsed');
    }

    function filterChapters(query) {
      const q = query.trim().toLowerCase();
      document.querySelectorAll('.chapter-btn').forEach(btn => {
        const text = (btn.dataset.keywords + ' ' + btn.textContent).toLowerCase();
        btn.style.display = (!q || text.includes(q)) ? 'flex' : 'none';
      });
    }

    window.renderVisibleMermaid = function() {
      if (!window.__mermaid) return;
      const activePane = document.querySelector('.chapter-pane.active');
      if (!activePane) return;
      const nodes = [...activePane.querySelectorAll('pre.mermaid:not([data-processed="true"])')];
      if (nodes.length) {
        window.__mermaid.run({ nodes }).catch(() => {});
      }
    };

    function selectChapter(secId, pushHash = true) {
      if (!sectionOrder.includes(secId)) secId = sectionOrder[0];
      document.querySelectorAll('.chapter-pane').forEach(p => p.classList.toggle('active', p.dataset.sec === secId));
      document.querySelectorAll('.chapter-btn').forEach(b => b.classList.toggle('active', b.dataset.sec === secId));

      const activeBtn = document.querySelector(`.chapter-btn[data-sec="${secId}"]`);
      if (activeBtn) {
        document.getElementById('active-sec-pill').textContent = activeBtn.dataset.code || secId;
      }

      const tocList = document.getElementById('toc-list');
      const items = tocBySection[secId] || [];
      tocList.innerHTML = items.length
        ? items.map(it => `<li><a class="lvl-${it.lvl}" href="#${it.id}">${it.label}</a></li>`).join('')
        : '<li><span style="font-size:12.5px;color:var(--text-muted)">세부 목차 없음</span></li>';

      if (window.renderMathInElement) {
        renderMathInElement(tocList, { delimiters: [{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}] });
      }
      if (pushHash) history.replaceState(null, '', '#sec=' + secId);
      window.scrollTo({ top: 0, behavior: 'instant' });
      window.renderVisibleMermaid();
      syncMascotOnScroll(0);
    }

    function toggleAllQuizzes() {
      const activePane = document.querySelector('.chapter-pane.active');
      if (!activePane) return;
      const items = [...activePane.querySelectorAll('details.quiz-toggle')];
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

    updateMascotVisibility(localStorage.getItem('chino-mascot-hidden') === '1');
    applyMascot('explain');

    function toggleMascot() {
      const nextHidden = !mascotEl.classList.contains('hidden');
      localStorage.setItem('chino-mascot-hidden', nextHidden ? '1' : '0');
      updateMascotVisibility(nextHidden);
    }

    function cycleMascotLine() {
      if (!mascotOrder.length) return;
      const idx = mascotOrder.indexOf(currentMascotTag);
      applyMascot(mascotOrder[(idx + 1) % mascotOrder.length]);
    }

    function syncMascotOnScroll(pct) {
      const activePane = document.querySelector('.chapter-pane.active');
      if (!activePane) return;
      const mid = window.innerHeight * 0.48;
      const cards = [...activePane.querySelectorAll('.chino-card, .chino-sticker-note')];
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
      const quizVisible = [...activePane.querySelectorAll('details.quiz-toggle')].some(el => {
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

    const hashMatch = location.hash.match(/sec=([^&]+)/);
    selectChapter(hashMatch ? decodeURIComponent(hashMatch[1]) : sectionOrder[0], false);
  </script>
</body>
</html>
"""


def build_book(manifest_path: Path, out_path: Path | None = None, embed: bool = False) -> Path:
    """Compile a JSON manifest of chapter sections into a unified HTML book."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    book_title = manifest.get("title", "Chino Unified Study Book")
    out_path = out_path or (manifest_path.parent / manifest.get("output", "unified_book.html"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_dir = out_path.resolve().parent

    config, alias_map, asset_dir = load_character_config()
    shared_img_cache: dict[str, str] = {}

    flat_sections: list[dict] = []
    for group in manifest.get("groups", []):
        for sec in group.get("sections", []):
            flat_sections.append(sec)

    nav_groups_html: list[str] = []
    panes_html: list[str] = []
    toc_by_section: dict[str, list[dict]] = {}
    section_order: list[str] = [sec["id"] for sec in flat_sections]

    for group in manifest.get("groups", []):
        group_title = html.escape(group["title"])
        btns: list[str] = []
        for sec in group.get("sections", []):
            sec_id = html.escape(sec["id"])
            code = html.escape(sec["code"])
            label = html.escape(sec["label"])
            kw = html.escape(sec.get("keywords", ""))
            btns.append(
                f'<li><button class="chapter-btn" type="button" data-sec="{sec_id}" '
                f'data-code="{code}" data-keywords="{kw}" onclick="selectChapter(\'{sec_id}\')">'
                f'<span class="sec-code">{code}</span><span>{label}</span></button></li>'
            )
        nav_groups_html.append(
            f'<div class="nav-group-title">{group_title}</div>'
            f'<ul class="chapter-list">{"".join(btns)}</ul>'
        )

    for idx, sec in enumerate(flat_sections):
        sec_id = sec["id"]
        md_file = (manifest_path.parent / sec["file"]).resolve()
        if not md_file.is_file():
            raise FileNotFoundError(f"Section Markdown not found: {md_file}")

        renderer = MarkdownRenderer(
            config=config,
            alias_map=alias_map,
            asset_dir=asset_dir,
            md_dir=md_file.parent,
            html_dir=html_dir,
            embed=embed,
        )
        renderer.img_cache = shared_img_cache
        raw_md = md_file.read_text(encoding="utf-8")
        body_html = renderer.render_blocks(raw_md)

        # Scope heading IDs per chapter to prevent duplicate ID collisions across chapters.
        prefixed_toc: list[dict] = []
        for lvl, hid, hlabel in renderer.toc:
            scoped_id = f"{sec_id}--{hid}"
            body_html = body_html.replace(f'id="{hid}"', f'id="{scoped_id}"').replace(
                f'href="#{hid}"', f'href="#{scoped_id}"'
            )
            prefixed_toc.append({"lvl": lvl, "id": scoped_id, "label": html.escape(hlabel)})
        toc_by_section[sec_id] = prefixed_toc

        prev_sec = flat_sections[idx - 1] if idx > 0 else None
        next_sec = flat_sections[idx + 1] if idx + 1 < len(flat_sections) else None
        prev_btn = (
            f'<button class="pager-btn" type="button" onclick="selectChapter(\'{html.escape(prev_sec["id"])}\')">'
            f'← {html.escape(prev_sec["code"])} {html.escape(prev_sec["label"])}</button>'
            if prev_sec
            else '<button class="pager-btn" type="button" disabled>← 첫 단원</button>'
        )
        next_btn = (
            f'<button class="pager-btn" type="button" onclick="selectChapter(\'{html.escape(next_sec["id"])}\')">'
            f'{html.escape(next_sec["code"])} {html.escape(next_sec["label"])} →</button>'
            if next_sec
            else '<button class="pager-btn" type="button" disabled>마지막 단원 →</button>'
        )

        panes_html.append(
            f'<section class="chapter-pane" id="sec-{html.escape(sec_id)}" data-sec="{html.escape(sec_id)}">'
            f"{body_html}"
            f'<nav class="chapter-pager">{prev_btn}{next_btn}</nav>'
            f"</section>"
        )

    mascot_data: dict[str, dict[str, str]] = {}
    for tag, info in config.get("tags", {}).items():
        img_src = image_src_for_html(asset_dir / info["file"], html_dir, embed, shared_img_cache)
        mascot_data[tag] = {
            "src": img_src,
            "label": info.get("label", tag),
            "line": info.get("sample_line", ""),
        }

    final_html = (
        BOOK_TEMPLATE.replace("__BOOK_TITLE__", html.escape(book_title))
        .replace("__NAV_GROUPS__", "\n".join(nav_groups_html))
        .replace("__CHAPTER_PANES__", "\n".join(panes_html))
        .replace("__TOC_BY_SECTION__", json.dumps(toc_by_section, ensure_ascii=False))
        .replace("__SECTION_ORDER__", json.dumps(section_order, ensure_ascii=False))
        .replace("__MASCOT_DATA__", json.dumps(mascot_data, ensure_ascii=False))
    )
    out_path.write_text(final_html, encoding="utf-8")
    return out_path


def upsert_section(
    manifest_path: Path,
    *,
    title: str | None,
    output: str | None,
    group_title: str,
    sec_id: str,
    code: str,
    label: str,
    file_rel: str,
    keywords: str = "",
) -> Path:
    """Create or update a section entry in book_manifest.json."""
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if title:
            manifest["title"] = title
        if output:
            manifest["output"] = output
    else:
        subject_name = manifest_path.parent.name
        manifest = {
            "title": title or f"{subject_name} 치노 통합 과외노트",
            "output": output or f"../{subject_name}_통합치노노트.html",
            "groups": [],
        }

    groups = manifest.setdefault("groups", [])
    target_group = next((g for g in groups if g.get("title") == group_title), None)
    if target_group is None:
        target_group = {"title": group_title, "sections": []}
        groups.append(target_group)

    new_entry = {
        "id": sec_id,
        "code": code,
        "label": label,
        "file": file_rel,
        "keywords": keywords,
    }
    sections = target_group.setdefault("sections", [])
    for idx, existing in enumerate(sections):
        if existing.get("id") == sec_id:
            sections[idx] = new_entry
            break
    else:
        sections.append(new_entry)

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Compile Chino Markdown chapters into one HTML book.")
    parser.add_argument("manifest", help="Path to book_manifest.json")
    parser.add_argument("--out", "-o", help="Optional output HTML path.")
    parser.add_argument("--embed", action="store_true", help="Embed character PNGs as base64 data URIs.")
    parser.add_argument("--add", action="store_true", help="Register/update a section in manifest before building.")
    parser.add_argument("--title", help="Book title (used when creating or updating manifest).")
    parser.add_argument("--output", help="Default output HTML path relative to manifest (with --add).")
    parser.add_argument("--group", help="Chapter group title (required with --add).")
    parser.add_argument("--id", dest="sec_id", help="Section ID slug, e.g. '3-4' (required with --add).")
    parser.add_argument("--code", help="Short badge code, e.g. '3.4' (required with --add).")
    parser.add_argument("--label", help="Sidebar section title (required with --add).")
    parser.add_argument("--file", dest="sec_file", help="Markdown file path relative to manifest (required with --add).")
    parser.add_argument("--keywords", default="", help="Space-separated search keywords for sidebar filter.")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    if args.add:
        required = ("group", "sec_id", "code", "label", "sec_file")
        missing = [f"--{k.replace('sec_', '')}" for k in required if not getattr(args, k)]
        if missing:
            parser.error(f"--add requires: {', '.join(missing)}")
        upsert_section(
            manifest_path,
            title=args.title,
            output=args.output,
            group_title=args.group,
            sec_id=args.sec_id,
            code=args.code,
            label=args.label,
            file_rel=args.sec_file,
            keywords=args.keywords,
        )

    out = build_book(manifest_path, Path(args.out) if args.out else None, embed=args.embed)
    print(f"Generated unified HTML book: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
