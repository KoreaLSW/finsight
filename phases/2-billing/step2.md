# Step 2: plan-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/USER_FLOWS.md` (3장 사용자 상태 표, J5 S5.1·S5.3·S5.4·S5.7·S5.12·S5.13, J6 S6.1~S6.4, S2.23)
- `/docs/ARCHITECTURE.md` (상태 관리: 결제 직후 새로고침)
- `/docs/UI_GUIDE.md` (버튼, 카드)
- `src/components/dashboard/` (`PlanStatus`, `UploadBlocked`, `UploadDropzone`), `src/app/dashboard/page.tsx`, `src/app/dashboard/analyses/[id]/page.tsx`
- `src/app/api/checkout/route.ts`, `src/app/api/portal/route.ts`, `src/lib/plan/`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

1. **버튼** (client, `src/components/billing/`)
   - `SubscribeButton`: `POST /api/checkout` → `window.location.href = url` (같은 탭, S5.3). 409 → `router.refresh()` (S5.7). 그 외 에러 → 문구 표시.
   - `ManageSubscriptionButton`: `POST /api/portal` → `window.location.href = url` (S6.1).
2. **상태별 배치** (USER_FLOWS 3장 표)
   - free: `PlanStatus`에 "구독하기"(보조 스타일).
   - free_exhausted: `UploadBlocked` 자리에 구독 카드 — "월 9,900원", "이용 한도 안에서 자유롭게 분석", "언제든 해지" + 구독하기 (S5.1).
   - active·cancel_scheduled: `PlanStatus`에 "구독 관리". `nearLimit`이면 경고 문구 (S5.12, S6.2).
   - limit_reached: 업로드 자리에 한도 안내 카드 + 구독 관리 (S5.13).
   - past_due: 업로드 자리에 결제 실패 카드 + 구독 관리 (S6.4).
3. **결제 직후 확인** (S5.4) — 대기 판단은 순수 함수로(TDD) `src/lib/plan/checkout-pending.ts`:
   ```ts
   export function checkoutPendingStatus(input: { elapsedMs: number; state: PlanState }): "waiting" | "confirmed" | "timeout";
   ```
   - `?checkout=success`이고 상태가 active 계열이 아니면 `CheckoutPending`(client)이 "결제 확인 중"을 보여주고 2초마다 `router.refresh()`, 30초가 지나면 "확인이 늦어지고 있어요. 잠시 후 새로고침해 주세요".
   - active 계열이 되면 "구독이 시작됐어요"를 보여주고 `router.replace("/dashboard")`로 쿼리를 지운다.
4. **결과 페이지** (S2.23): 무료 소진 안내에 구독하기 버튼을 붙인다.
5. 체크아웃에서 결제 없이 돌아오면(S5.5) `?checkout=success`가 없으므로 평소 대시보드 그대로다 — 별도 처리를 만들지 않는다. 카드 거절(S5.6)은 Polar 체크아웃 화면이 처리하므로 구현할 것이 없다.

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
   - UI_GUIDE 안티패턴에 걸리는 스타일이 없는가?
3. 결과에 따라 `phases/2-billing/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 사용자에게 이용 한도의 원화 금액이나 사용액을 보여주지 마라. 이유: USER_FLOWS 3장 규칙.
- 클라이언트에서 Polar를 직접 호출하지 마라. 이유: CLAUDE.md CRITICAL 서버 전용 규칙.
- 해외결제 카드 안내 문구를 넣지 마라. 이유: Polar의 원화·국내 카드 지원 여부를 확인한 뒤 결정한다(PRD 확인 필요).
- 기존 테스트를 깨뜨리지 마라.
