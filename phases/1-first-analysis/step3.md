# Step 3: plan-rules

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/USER_FLOWS.md` (3장 사용자 상태 표와 규칙, J5 S5.11~S5.15, J6 S6.2~S6.4, 6장 에러 코드)
- `/docs/ARCHITECTURE.md` (DB 표, 비용·한도 규칙)
- `/docs/ADR.md` (ADR-010)
- `src/lib/errors.ts`, `src/lib/format.ts`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

`src/lib/plan/` 아래 순수 함수 (TDD, 테스트 이름에 시나리오 ID):

```ts
// constants.ts
export const FREE_ANALYSES = 3;
export const PERIOD_LIMIT_KRW = 5000;
export const KRW_PER_USD = 1500;
export const LIMIT_WARN_RATIO = 0.8;

// cost.ts
export function costUsd(usage: { input_tokens: number; output_tokens: number }, price: { inputPerMTok: number; outputPerMTok: number }): number;

// state.ts
export interface SubscriptionRow { status: string; currentPeriodStart: string | null; currentPeriodEnd: string | null; cancelAtPeriodEnd: boolean }
export type PlanState =
  | { kind: "free"; remaining: number }
  | { kind: "free_exhausted" }
  | { kind: "active"; nextBillingAt: string; nearLimit: boolean }
  | { kind: "cancel_scheduled"; endsAt: string; nearLimit: boolean }
  | { kind: "limit_reached"; resetsAt: string }
  | { kind: "past_due" };
export function getPlanState(input: { freeUsed: number; subscription: SubscriptionRow | null; periodCostUsd: number }): PlanState;
export function checkCanAnalyze(state: PlanState): { ok: true; chargesFree: boolean } | { ok: false; error: AppError };

// messages.ts — 대시보드 상단 문구 (USER_FLOWS 3장 표 그대로)
export function planStatusMessage(state: PlanState): { text: string; warning?: string };
```

### 규칙 (USER_FLOWS 3장)
1. 판정 순서: `status === "past_due"` → 결제 실패. `status === "active"`이면 → 사용액(`periodCostUsd × KRW_PER_USD`) ≥ `PERIOD_LIMIT_KRW`면 `limit_reached`, 아니고 `cancelAtPeriodEnd`면 `cancel_scheduled`, 아니면 `active`. 그 외 status 또는 구독 없음 → `freeUsed < FREE_ANALYSES`면 `free`, 아니면 `free_exhausted`.
2. `nearLimit` = 사용액 ≥ 한도 × `LIMIT_WARN_RATIO` (S5.12). `resetsAt`·`nextBillingAt`·`endsAt` = `currentPeriodEnd`.
3. `checkCanAnalyze`: free → `{ ok: true, chargesFree: true }`. active·cancel_scheduled → `chargesFree: false` (S5.11). free_exhausted → FREE_EXHAUSTED, past_due → PAYMENT_FAILED (S6.4), limit_reached → LIMIT_REACHED, `date`는 `formatMonthDayKST(resetsAt)` (S5.13).
4. `planStatusMessage`: USER_FLOWS 3장 "대시보드 상단" 열의 문구. 날짜는 `formatMonthDayKST`. `nearLimit`이면 `warning`에 "이번 결제 주기 이용 한도의 80% 이상을 사용했어요".
5. 구독자에게 원화 사용액을 문구로 노출하지 않는다.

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
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- DB나 Polar를 호출하지 마라. 이유: 이 step은 판정 규칙만 만든다. 데이터 조회는 analyses-api step과 Phase 2에서 한다.
- 상수를 다른 파일에 중복 정의하지 마라. 이유: 한도·무료 횟수는 `src/lib/plan/constants.ts` 한 곳에서만 바꾼다.
- 기존 테스트를 깨뜨리지 마라.
