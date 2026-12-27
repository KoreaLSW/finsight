# Step 0: demo-guide

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/USER_FLOWS.md (S1.3, S1.4)
- /docs/PRD.md (F1, F8)
- /docs/ARCHITECTURE.md (§1 lib/demo, §9 클라이언트 이벤트, §11)
- src/components/result/, src/lib/analysis/, src/types/index.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **샘플 데이터** `src/lib/demo/`(TDD): 이어지는 두 기간(각 60일 이상)의 합성 거래를 고정값으로 만들고 `aggregate`로 계산해 `SAMPLE_RESULT`, `compareAnalyses`로 `SAMPLE_COMPARISON`을 만든다. 요약·제안은 숫자 없는 고정 문장. 카테고리 증감, 새 정기결제, 사라진 정기결제, "추정" 항목, 환불이 하나씩은 보이게 한다. 날짜는 고정해 `now`에 의존하지 않는다.
2. **`/demo`**: 위에 "가상의 데이터로 만든 예시예요", `ResultView`, `Comparison`에 "구독자 전용 기능" 표시, 아래에 로그인 버튼(로그인 상태면 대시보드).
3. **`@vercel/analytics`** 설치, 루트 레이아웃에 `<Analytics />` 한 번. 로그인 버튼은 `track("login_cta_click", { location: "demo" })`를 보내는 공용 컴포넌트 `src/components/ui/LoginCta.tsx`로 만든다.
4. **`/guide`**: 카드·은행의 일반적인 절차(로그인 → 이용내역 조회 → 기간 선택 → 엑셀·CSV 저장), 암호 걸린 엑셀 해제 방법, 형식·크기·건수(상수에서), 비교 기능을 쓰려면 기간이 겹치지 않게 받으라는 안내.

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
```

## 검증 절차

1. 위 AC 커맨드를 실행한다. `npm run build`는 환경변수 없이 성공해야 한다.
2. 아키텍처 체크리스트를 확인한다:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/3-acquisition/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 특정 카드사·은행의 메뉴 경로를 쓰지 마라. 이유: 검증하지 않았다. 사람이 확인해 추가한다(S1.4).
- 결과 컴포넌트를 복사하지 마라. 이유: 실제 화면과 같은 컴포넌트를 써야 한다.
- 샘플 숫자를 손으로 적지 마라. 이유: 분석 코드로 계산해야 실제 결과와 어긋나지 않는다.
- 기존 테스트를 깨뜨리지 마라.
