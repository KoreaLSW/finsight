# Step 1: landing

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/LANDING.md (전체)
- /docs/UI_GUIDE.md (안티패턴, 레이아웃, 타이포그래피)
- /docs/USER_FLOWS.md (S1.1, S1.2)
- src/lib/demo/, src/components/result/, src/components/ui/, src/lib/plan/constants.ts, src/lib/file/limits.ts, src/lib/site.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. `src/app/page.tsx`를 랜딩으로 바꾸고 섹션은 `src/components/landing/`에 둔다. LANDING.md의 순서와 문구를 그대로 쓴다.
2. 가격·무료 횟수·파일 한도는 상수에서 가져온다.
3. `{확인 필요}`가 붙은 문구는 화면에 내보내지 않는다. 해당 문장이나 항목을 빼고, 뺀 목록을 step summary에 적는다.
4. 히어로 미리보기는 `SAMPLE_RESULT`로 실제 컴포넌트를 렌더링한다.
5. 로그인 버튼은 `LoginCta`로 `landing_hero`·`landing_pricing`을 보낸다. 로그인 상태면 "대시보드로 가기".
6. FAQ는 `<details>`. metadata에 제목·설명을 넣되 루트의 `robots` 설정을 덮어쓰지 않는다.
7. 렌더링 테스트: 가격표에 "지난 분석과 비교"가 구독 쪽에만 있고, 출력에 `확인 필요`와 중괄호 자리표시가 없다.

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

- LANDING.md에 없는 문구나 수치를 더하지 마라. 이유: 검증되지 않은 주장 금지.
- 가격표에서 바로 체크아웃을 열지 마라. 이유: 구독은 로그인 후 대시보드에서 한다.
- 등장 애니메이션·그라데이션을 넣지 마라. 이유: UI_GUIDE 안티패턴.
- 기존 테스트를 깨뜨리지 마라.
