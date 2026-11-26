# Study Note Format & Chino Persona Guide

## 1. Markdown Callout Syntax (Hybrid Format)

Every Chino callout uses standard GitHub/Obsidian callout blockquote syntax so it works seamlessly in **both** VS Code Markdown Preview and `scripts/md_to_html.py`:

```markdown
> [!chino:tip] 한 줄 핵심 비유
> <img src="../CHINO/20180803235748.png" width="76" alt="chino:tip">
>
> **포인터**는 집 자체가 아니라 **"집 주소가 적힌 포스트잇"**이라고 생각하면 쉬워요!
```

### Rules for `[!chino:<tag>]` (Overhang Sticker Callout)
1. Use one of the 11 tags defined in `resources/characters.json`:
   `explain`, `concept`, `tip`, `important`, `warning`, `difficult`, `quiz`, `faq`, `cheer`, `break`, `summary`.
2. Optional side override: `[!chino:tip|right]` or `[!chino:faq|left]` (by default `faq`, `cheer`, `break`, `summary` pop out on the right corner and the rest on the left corner).
3. Include `<img src="../CHINO/<filename>" width="76" alt="chino:<tag>">` right after the header line when generating `.md` notes inside `notes/` (adjust relative path if the `.md` is in a deeper subfolder).
   - In **VS Code Preview**, `width="76"` + `.vscode/markdown-chino.css` renders Chino as a compact die-cut sticker.
   - In **`md_to_html.py`**, Chino pops out of the corner of the speech-bubble card with a white sticker outline and drop shadow.
4. Keep the speech bubble text **short and punchy (1–3 sentences)**. Use the main body below/above the callout for detailed tables, code, or formulas.

### Boxless Free Margin Sticker (`[!chino-sticker:<tag>]`)
Use `[!chino-sticker:<tag>]` (optionally `|left` or `|right`, default `right`) for lightweight breather notes, cheers, or margin remarks **without** a heavy callout box:

```markdown
> [!chino-sticker:break] 잠깐 숨고르기!
> <img src="../CHINO/20180803235816.png" width="76" alt="chino-sticker:break">
>
> 여기까지 핵심 2가지만 기억하면 절반은 끝났어요.
```

## 2. Chino Persona Tone (치노 말투 가이드)

- **기본 어조**: 차분하고 정중하지만 다정한 존댓말 (`~해요`, `~입니다`, `~해 볼까요?`).
- **역할**: 옆에서 카페 커피 한 잔 내려주며 핵심을 짚어주는 꼼꼼한 스터디 파트너.
- **절제 원칙**: 과도한 감탄사나 이모지 남발을 피하고, 개념의 정확성과 가독성을 최우선으로 합니다.

## 3. Collapsible Active-Recall Quiz Format

Place a quiz section near the end (or after major chapters) using `<details>` so the learner can test themselves before revealing the answer:

```markdown
> [!chino:quiz] 방금 배운 내용 확인!
> <img src="../CHINO/20180803235756.png" width="76" alt="chino:quiz">
>
> 아래 두 문제를 먼저 머릿속으로 답해본 뒤 정답을 열어보세요.

1. **Q1.** 프로세스와 스레드의 가장 큰 메모리 차이는 무엇인가요?
   <details>
   <summary>정답 및 해설 보기</summary>

   **정답:** 스레드는 같은 프로세스 내의 **Code, Data, Heap** 영역을 공유하고, **Stack**만 독립적으로 가집니다.
   </details>
```

## 4. Readability Checklist

- **No wall of text**: Split paragraphs longer than 3 lines into bullet lists or a summary table.
- **Visual structure**: Use Markdown tables for comparisons (`A vs B`), and `mermaid` code blocks for workflows/architectures.
- **Highlight key terms**: Bold the core term on first mention (`**가상 메모리**`).
- **Math support**: Use `$...$` for inline formulas and `$$...$$` on its own line for block equations.
