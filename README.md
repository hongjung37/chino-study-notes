# Chino Study Notes — Antigravity Skill

강의 PDF나 수업 노트를 **VS Code 마크다운 프리뷰**와 **캐릭터 스티커 기반 인터랙티브 HTML 학습 노트**로 정리해 주는 **Antigravity Skill**입니다.  
매번 이미지 생성 API를 호출하지 않고, 로컬 폴더에 준비한 **고정 캐릭터 PNG 세트**를 상황 태그(`[!chino:tip]`, `[!chino:warning]` 등)에 맞춰 재사용하므로 **추가 API 비용 없이** 노트를 계속 쌓아갈 수 있습니다.

## 주요 특징

- **캐릭터 다이컷 스티커 UI:** 투명 PNG 윤곽선을 따라 흰 칼선·그림자가 붙는 오버행 말풍선 카드(`[!chino:태그]`), 박스 없는 여백 스티커(`[!chino-sticker:태그]`), 스크롤 연동 플로팅 마스코트를 지원합니다.
- **하이브리드 워크플로우:**
  - `.md` 원본은 Git 관리·VS Code 마크다운 프리뷰(`.vscode/markdown-chino.css`)에 최적화되어 있습니다.
  - `.html` 변환은 외부 패키지 의존성 없는 로컬 Python 스크립트로 처리되며, 좌측 목차(TOC), 다크/라이트 모드, 접이식 복습 퀴즈, KaTeX 수식, Mermaid 다이어그램, PDF 인쇄 레이아웃을 제공합니다.
- **과목별 누적 통합 책 빌드 (`build_book.py`):** 주차별/챕터별 노트를 계속 추가하면서 한 권의 통합 HTML 책(단원 전환, 키워드 검색, 이전/다음 단원 이동)으로 컴파일할 수 있습니다.
- **PDF 텍스트 추출기 (`extract_pdf.py`):** `pypdf` 가 설치된 환경에서 강의 PDF를 페이지별로 추출해 대용량 슬라이드도 토큰 부담을 줄여 정리할 수 있습니다.

## 폴더 구조

```text
.
├── .agents/skills/chino-study-notes/
│   ├── SKILL.md                  # Antigravity 스킬 지침
│   ├── resources/characters.json # 11종 표정 태그 및 컬러 매핑
│   ├── references/note-format.md # 마크다운/콜아웃/퀴즈 문법 가이드
│   └── scripts/
│       ├── extract_pdf.py        # 강의 PDF 텍스트 추출기
│       ├── md_to_html.py         # 단일 MD → 스티커 HTML 변환기
│       └── build_book.py         # 과목별 다중 챕터 통합 HTML 컴파일러
├── .vscode/                      # VS Code 마크다운 프리뷰 전용 CSS
├── CHINO/                        # 캐릭터 투명 PNG 넣는 곳 (CHINO/README.md 참고)
├── materials/                    # 강의 PDF 보관 폴더 (gitignored)
└── notes/
    └── sample_chino_guide.md     # 11종 태그 미리보기 샘플 노트
```

## 시작하기

### 1. 캐릭터 PNG 준비
저작권 문제로 저장소에는 캐릭터 PNG가 포함되어 있지 않습니다.  
[CHINO/README.md](CHINO/README.md)를 참고해 원하는 투명 배경 PNG들을 `CHINO/` 폴더에 넣고, 필요시 [.agents/skills/chino-study-notes/resources/characters.json](.agents/skills/chino-study-notes/resources/characters.json) 의 파일명을 맞춰 주세요.

### 2. Antigravity에서 바로 쓰기
이 저장소를 워크스페이스로 열고 `materials/` 에 강의 PDF를 넣은 뒤 아래처럼 요청하면 됩니다.

- **단일 노트 생성:** `"materials/lecture1.pdf 치노 노트로 정리해줘"`
- **과목별 누적 통합 노트 추가:** `"응수 3.4절 PDF 정리해서 기존 통합본에 추가해줘"`

### 3. 수동 CLI 변환 (토큰 0원)

**단일 노트 변환:**
```powershell
python .agents/skills/chino-study-notes/scripts/md_to_html.py "notes/sample_chino_guide.md"
```

**과목 통합 책에 단원 등록 및 빌드:**
```powershell
python .agents/skills/chino-study-notes/scripts/build_book.py "notes/<과목명>/book_manifest.json" `
  --add --group "Chapter 1. 첫 단원" --id "1-1" --code "1.1" `
  --label "단원 제목" --file "1_1_단원제목.md" --keywords "검색 키워드"
```

> 태블릿·스마트폰으로 HTML 파일 하나만 빼서 보고 싶을 때는 `--embed` 옵션을 붙이면 캐릭터 PNG가 Base64로 내장됩니다.

## 요구 사항

- Python 3.10+ (HTML 변환기 `md_to_html.py`, `build_book.py` 는 Python 표준 라이브러리만 사용)
- PDF 추출기 `extract_pdf.py` 사용 시 `pip install pypdf`
