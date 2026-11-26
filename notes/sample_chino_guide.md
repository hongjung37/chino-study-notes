# 샘플 노트: 치노(Chino) 캐릭터 태그 & 학습 템플릿 가이드

이 문서는 **VS Code Markdown Preview**와 **로컬 HTML 변환기(`md_to_html.py`)**에서 11종의 치노 캐릭터 태그가 어떻게 작동하는지 한눈에 확인하기 위한 샘플 노트입니다.

> [!chino:explain] 오늘 배울 내용 안내
> <img src="../CHINO/20180803235713.png" width="76" alt="chino:explain">
>
> 안녕하세요! 앞으로 수업 PDF를 주시면 이렇게 **표·다이어그램·핵심 요약·치노 말풍선**이 결합된 정리 노트로 만들어 드릴게요.

---

## 1. 치노 11종 표정 태그 매핑표

| 태그 | 용도 | VS Code / HTML 표시 라벨 |
| :--- | :--- | :--- |
| `[!chino:explain]` | 단원 시작, 목차 및 흐름 안내 | 수업 안내 |
| `[!chino:concept]` | 용어 정의 및 원리 설명 | 핵심 원리 |
| `[!chino:tip]` | 한 줄 비유, 암기 비법 | 한 줄 꿀팁 |
| `[!chino:important]` | 시험 출제 1순위, 필수 암기 | 시험·핵심 포인트 |
| `[!chino:warning]` | 자주 틀리는 함정, 예외 주의 | 실수 주의 |
| `[!chino:difficult]` | 어려운 추상 개념 쪼개기 | 고비 구간 |
| `[!chino:faq]` | "왜 이렇게 쓸까?" 의문 해소 | 왜 그럴까? Q&A |
| `[!chino:cheer]` | 예제 코드 및 실전 연습 | 실전 적용 |
| `[!chino:break]` | 중간 3줄 정리 타임 | 중간 숨고르기 |
| `[!chino:quiz]` | 셀프 복습 퀴즈 | 복습 퀴즈 |
| `[!chino:summary]` | 단원 마무리 요약 | 단원 마무리 |

---

## 2. 실제 본문 적용 예시 (운영체제: 프로세스 vs 스레드 맛보기)

> [!chino:concept] 기본 개념부터 차분하게
> <img src="../CHINO/20180803235911.png" width="76" alt="chino:concept">
>
> **프로세스(Process)**는 실행 중인 프로그램의 단위이고, **스레드(Thread)**는 그 안에서 실제로 코드를 실행하는 작업 흐름 단위입니다.

### 흐름도 (Mermaid 다이어그램 지원)

```mermaid
flowchart LR
    A["수업 PDF (materials/)"] --> B["extract_pdf.py 텍스트 추출"]
    B --> C["노트 구조화 (notes/*.md)"]
    C --> D["VS Code 프리뷰 바로 보기"]
    C --> E["md_to_html.py 변환 (notes/*.html)"]
```

> [!chino:tip] 한 줄 비유로 기억하기
> <img src="../CHINO/20180803235748.png" width="76" alt="chino:tip">
>
> 프로세스는 **"독립된 카페 매장"**이고, 스레드는 그 매장 안에서 주문을 처리하는 **"바리스타 여러 명"**이라고 생각하면 쉬워요!

> [!chino:important] 시험에 꼭 나오는 메모리 공유 여부
> <img src="../CHINO/20180803235550.png" width="76" alt="chino:important">
>
> 같은 프로세스 안의 스레드들은 **Code · Data · Heap**을 공유하고, **Stack**만 각자 따로 가집니다.

> [!chino:warning] 여기서 자주 틀려요!
> <img src="../CHINO/20180803235725.png" width="76" alt="chino:warning">
>
> "스레드가 가벼우니까 무조건 빠르다"라고 생각하기 쉽지만, **공유 자원(Heap)**을 동시에 수정할 때는 **동기화(Mutex/Lock)** 비용과 데드락 위험이 따라옵니다.

---

## 3. 나머지 상황별 카드 미리보기

> [!chino:difficult] 처음 볼 때 헷갈리는 컨텍스트 스위칭
> <img src="../CHINO/20180803235722.png" width="76" alt="chino:difficult">
>
> 레지스터와 PCB(Process Control Block)라는 말이 한꺼번에 나오면 복잡하죠. 딱 **"하던 일 책갈피 꽂아두고 다음 일 꺼내오기"**로만 먼저 이해해 보세요.

> [!chino:faq] 왜 굳이 멀티프로세스 대신 멀티스레드를 쓸까요?
> <img src="../CHINO/20180803235758.png" width="76" alt="chino:faq">
>
> 프로세스 간 전환은 메모리 주소 공간까지 갈아끼워야 해서 무겁지만, 스레드는 메모리를 공유해서 전환 비용이 훨씬 적기 때문이에요.

> [!chino:cheer] 코드 & 수식도 깔끔하게!
> <img src="../CHINO/20180803235808.png" width="76" alt="chino:cheer">
>
> 코드 블록 복사 버튼과 KaTeX 수식($T_{\text{total}} = T_{\text{exec}} + T_{\text{switch}}$)도 바로 쓸 수 있습니다.

```python
import threading

def worker(name: str) -> None:
    print(f"[{name}] 스레드 작업 실행 중")

t = threading.Thread(target=worker, args=("Chino",))
t.start()
t.join()
```

> [!chino-sticker:break] 잠깐 숨 고르기 (중간 2줄 정리)
> <img src="../CHINO/20180803235816.png" width="76" alt="chino-sticker:break">
>
> 1) 프로세스는 자원 할당의 단위, 스레드는 실행의 단위입니다.  
> 2) 스레드는 **Stack만 독립**, 나머지는 **공유**합니다.

---

## 4. 복습 퀴즈 & 마무리

> [!chino:quiz] 방금 본 내용 바로 확인해 볼까요?
> <img src="../CHINO/20180803235756.png" width="76" alt="chino:quiz">
>
> 정답을 바로 누르지 말고, 머릿속으로 먼저 떠올려 보세요!

1. **Q1.** 한 스레드에서 오류가 발생해 프로세스가 종료되면, 같은 프로세스의 다른 스레드는 어떻게 될까요?
   <details>
   <summary>정답 및 해설 보기</summary>

   **정답:** 같은 프로세스 공간을 공유하므로 **함께 종료**될 수 있습니다. (반면 프로세스 간에는 메모리 공간이 격리되어 있어 서로 영향을 주지 않습니다.)
   </details>

> [!chino:summary] 오늘 정리 완료!
> <img src="../CHINO/20180803235851.png" width="76" alt="chino:summary">
>
> - [x] `materials/` 폴더에 수업 PDF 넣기
> - [x] 치노 노트로 `.md` + `.html` 동시 생성하기
> - [ ] HTML 우측 상단 버튼으로 **다크 모드 / PDF 인쇄** 테스트해 보기!
