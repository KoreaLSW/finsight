# Step 1: landing

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/LANDING.md` (문구 — 그대로 쓴다)
- `/docs/UI_GUIDE.md` (원칙, 안티패턴, 레이아웃, 타이포그래피)
- `/docs/USER_FLOWS.md` (J1 S1.1, S1.2, S1.7, S1.8, S1.12)
- `src/components/result/`, `src/lib/demo/sample-result.ts`, `src/components/ui/SiteHeader.tsx`, `src/lib/site.ts`, `src/services/supabase/server.ts`(`getUser`)

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

`src/app/page.tsx`의 임시 홈을 랜딩으로 바꾼다. 섹션별 컴포넌트는 `src/components/landing/`에 둔다.

1. LANDING.md의 섹션 1~8을 순서대로, 문구를 그대로 쓴다. `{…}` 자리표시는 `src/lib/site.ts` 상수로 채운다(문의 이메일 = `CONTACT_EMAIL`).
2. **히어로 미리보기**: 이미지가 아니라 `StatTiles`·`CategoryBars`에 `SAMPLE_RESULT`를 넣어 렌더링한다. 모바일에서는 문구 아래로 내려간다.
3. **로그인 상태** (S1.7): 히어로·가격표 버튼이 `/dashboard`로 가고 문구는 "대시보드로 가기".
4. **비로그인** (S1.1, S1.8): 히어로 버튼과 가격표의 두 버튼 모두 `/login`.
5. **보조 링크** "샘플 결과 먼저 보기" → `/demo` (S1.12).
6. 가격 섹션에 `id="pricing"`, 헤더의 "가격" 링크는 `/#pricing`. LANDING.md의 해외결제 안내 문장은 넣지 않는다(확인 전).
7. FAQ는 `<details>`/`<summary>`. 여러 카드는 파일마다 따로 분석한다는 항목(S4.4)과 분류가 틀릴 수 있다는 항목(S3.10)이 들어 있어야 한다. 지난 분석과 비교하는 기능은 없다(S4.5) — 있는 것처럼 쓰지 않는다.
8. metadata: title, description, openGraph title·description(이미지 없음).
9. 360px 폭에서 가로 스크롤이 생기지 않는다 (S1.2).

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
```

## 검증 절차

1. 위 AC 커맨드를 실행한다.
2. 아키텍처 체크리스트를 확인한다:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
   - UI_GUIDE 안티패턴(블러, 그라데이션 글자, "Powered by AI", 글로우, 보라색, 배경 원형 장식, 균일한 rounded-2xl)이 하나도 없는가?
3. 결과에 따라 `phases/3-acquisition/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- LANDING.md에 없는 문구(과장 표현, "AI 혁신", 근거 없는 시간·수치)를 추가하지 마라. 이유: LANDING.md 원칙.
- 스크롤 등장 애니메이션, 호버 확대를 넣지 마라. 이유: UI_GUIDE 애니메이션 규칙.
- 가격표 구독 버튼에서 바로 체크아웃을 호출하지 마라. 이유: 구독은 로그인 후 대시보드에서 한다(S1.8).
- 기존 테스트를 깨뜨리지 마라.
