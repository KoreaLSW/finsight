# Step 3: plan-rules

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/USER_FLOWS.md (§3 사용자 상태, S2.27~S2.30, S5.7~S5.12, S5.17)
- /docs/ARCHITECTURE.md (§7 비용·예약액·한도·요청 제한, §8 유효 구독 선택)
- /docs/ADR.md (ADR-009)
- src/lib/errors.ts, src/lib/format.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

`src/lib/plan/`에 순수 함수로 만든다(TDD).

```ts
// constants.ts — 무료 3회, 9,900원, 한도 5,000원, 환율 1,500, 경고 0.8. 다른 곳에 중복 정의하지 않는다
// pricing.ts
export const PRICES: Record<string, { input: number; output: number }>;      // µUSD/토큰. claude-opus-5-6 = 4 / 20
export function costMicroUsd(model: string, usage: { inputTokens: number; outputTokens: number }): number; // 올림
// call-limits.ts — ARCHITECTURE §7 표의 호출별 요청 바이트·max_tokens·타임아웃·재시도·동시 수와 형식 오버헤드
export function reservationMicroUsd(uniqueTextValues: number): number;
// subscription.ts
export interface SubscriptionRow { status: string; currentPeriodStart: string; currentPeriodEnd: string; cancelAtPeriodEnd: boolean; startedAt: string; endedAt: string | null }
export function selectSubscription(rows: SubscriptionRow[]): SubscriptionRow | null;
// state.ts
export type PlanState =
  | { kind: "past_due" }
  | { kind: "limit_reached"; resetsAt: string }
  | { kind: "cancel_scheduled"; endsAt: string; nearLimit: boolean }
  | { kind: "active"; nextBillingAt: string; nearLimit: boolean }
  | { kind: "free"; remaining: number }
  | { kind: "free_exhausted" };
export function getPlanState(input: { freeUsed: number; subscription: SubscriptionRow | null; usedMicroUsd: number; now: Date }): PlanState;
export function uploadError(state: PlanState): AppError | null;               // S2.29
export function planMessage(state: PlanState): { text: string; warning?: string }; // USER_FLOWS §3 문구
// retry-at.ts — 다음 날 00:00(KST) 계산. 무료 일일 실패 3회는 constants.ts
```

- 판정 순서는 USER_FLOWS §3 표의 위에서 아래다. 해지됨은 `free` 또는 `free_exhausted`가 된다.
- ARCHITECTURE §7의 수치를 테스트로 고정한다: 구독 한도 3,333,333 µUSD, 최소 예약액 602,912(N ≤ 100), 최대 2,891,648(N = 1,000), 최소 예약액 < 한도 × 20%. 계산이 문서와 다르면 값을 맞추려 하지 말고 `blocked`로 멈추고 계산 근거를 적는다.
- `current_period_end`와 정확히 같은 시각은 이용 불가로 본다.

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
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- DB·Polar를 호출하지 마라. 이유: 판정 규칙만 만드는 step이다.
- 비용의 원화 금액을 문구에 넣지 마라. 이유: 사용자에게 보여 주지 않는다(USER_FLOWS §3).
- 비교 이용 가능 판정을 만들지 마라. 이유: Phase 2 compare step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
