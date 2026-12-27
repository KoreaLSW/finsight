# Step 2: analysis-engine

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/PRD.md (분석 정확성 규칙 6~12)
- /docs/ARCHITECTURE.md (§3 AnalysisResult와 불변식, §7 summarize 입력)
- /docs/USER_FLOWS.md (J3 S3.2~S3.7)
- src/types/index.ts, src/lib/normalize/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

`src/lib/analysis/`에 순수 함수로 만든다(TDD).

```ts
// aggregate.ts
export function aggregate(input: { source: "card" | "bank"; transactions: Transaction[]; excluded: Record<ExclusionReason, number>;
  classes: Record<string, MerchantClass>; hasUncertainTransfers: boolean; ignoredSheets: number }): AnalysisCore;
// recurring.ts
export function detectRecurring(transactions: Transaction[], classes: Record<string, MerchantClass>): AnalysisResult["recurring"];
// period.ts
export function periodDays(period: { start: string; end: string }): number;   // 양 끝 포함
// insights.ts
export interface InsightsInput { /* 카테고리 순액·비율, 추이, 정기결제 건수·합계, 안내 코드 */ }
export function buildInsightsInput(core: AnalysisCore): InsightsInput;
export function cleanInsights(raw: { summary: string; tips: string[] }): AnalysisResult["insights"];
// notices.ts
export function noticeMessage(code: NoticeCode): string;
```

- 분류에 없는 가맹점과 `sendable = false`는 기타. 환불은 그 가맹점의 카테고리에서 상계한다.
- 추이는 62일 이하면 일별, 초과면 월별이며 거래가 없는 날·달도 0으로 채운다.
- 정기결제 `pattern`: 같은 가맹점의 지출 2회 이상, 이어지는 간격이 모두 25~35일, 금액이 모두 중앙값 ±10% 이내. 월 금액은 중앙값. 이 조건을 만족하지 않고 `subscriptionService`면 `service_name`, 월 금액은 합계 ÷ 거래가 있는 달 수(반올림). `sendable = false`와 환불은 후보에서 뺀다.
- `cleanInsights`: 숫자(전각 포함)가 든 문장을 버리고 제안은 최대 3개. 요약은 문장 단위로 버린다.
- ARCHITECTURE §3 불변식을 모든 정상 fixture에 대해 테스트한다. 순지출 0 이하, 양수 카테고리 없음(S3.4), 59일·60일·62일·63일 경계를 포함한다.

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

- 요약 입력에 가맹점명·개별 거래를 넣지 마라. 이유: Claude에 보내는 요약 데이터는 집계값뿐이다(ARCHITECTURE §7).
- 지난 분석 비교를 만들지 마라. 이유: Phase 2 compare step의 범위다.
- 금액에 부동소수 오차를 남기지 마라. 이유: 원 단위 정수여야 한다. 비율만 소수다.
- 기존 테스트를 깨뜨리지 마라.
