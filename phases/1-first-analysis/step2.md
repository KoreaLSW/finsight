# Step 2: analysis-engine

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ARCHITECTURE.md` (`AnalysisResult`)
- `/docs/ADR.md` (ADR-007 숫자는 코드, 말은 Claude)
- `/docs/USER_FLOWS.md` (J3: S3.2~S3.7)
- `src/types/index.ts`
- `src/lib/transactions/normalize.ts`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

`src/lib/analysis/` 아래 순수 함수 (TDD, 테스트 이름에 시나리오 ID):

```ts
// aggregate.ts
export function aggregate(input: {
  transactions: Transaction[];
  excluded: AnalysisResult["totals"]["excluded"];
  classes: Record<string, MerchantClass>; // 가맹점명 → 분류. 없는 가맹점은 기타/구독 아님
}): AnalysisCore;
export function detectRecurringPatterns(transactions: Transaction[]): { merchant: string; monthlyAmount: number; occurrences: number }[];

// insights.ts
export function buildInsightsInput(core: AnalysisCore, transactions: Transaction[]): InsightsInput;
export function sanitizeInsights(raw: { summary: string; tips: string[] }): AnalysisResult["insights"];

// notices.ts
export type Notice = "SHORT_PERIOD" | "HIGH_OTHER" | "EXCLUDED_ROWS";
export function resultNotices(result: AnalysisResult): Notice[];
export function noticeMessage(notice: Notice, result: AnalysisResult): string;
```

### 규칙
1. `schemaVersion`은 1.
2. **period**: 거래 날짜의 최솟값~최댓값. 기간 일수 = 끝 - 시작 + 1.
3. **totals**: `spending` = 모든 거래 금액 합(취소 음수 포함), `transactionCount` = 양수 거래 수, `excluded`는 입력 그대로.
4. **categories**: 가맹점 분류로 카테고리별 합계(음수는 그 가맹점 카테고리에서 상계). 합계가 0보다 큰 카테고리만, 금액 내림차순, 단 '기타'는 항상 마지막. `ratio` = amount / spending, 합이 1(±0.001).
5. **trend** (S3.2): 기간 62일 이하면 `day` — 기간의 모든 날짜를 0원 포함해 채운다. 초과면 `month`("YYYY-MM") — 모든 달을 채운다. 점들의 합 = spending.
6. **recurring**
   - 패턴(S3.5): 같은 가맹점의 양수 거래가 2회 이상, 날짜순 연속 간격이 모두 25~35일, 모든 금액이 중앙값의 ±10% 이내 → `monthlyAmount` = 중앙값(정수), `source: "pattern"`.
   - 기간이 45일 미만이면 패턴 탐지를 하지 않는다 (S3.3).
   - `classes`에서 `isSubscription: true`인 가맹점 중 패턴에 없는 것 → `monthlyAmount` = 그 가맹점 합계 / 거래가 있었던 서로 다른 달 수(정수), `source: "ai"`.
   - `monthlyAmount` 내림차순.
7. **buildInsightsInput**: 집계값만 담는다. `topMerchants`는 금액 상위 10개 가맹점(합계·건수). 개별 거래 행·날짜별 내역은 넣지 않는다.
8. **sanitizeInsights** (S3.7): `tips`는 앞뒤 공백 제거, 빈 값과 숫자(0-9, 전각 ０-９)가 든 항목 제거, 최대 3개. `summary`에 숫자가 있으면 `""`.
9. **resultNotices**: 기간 45일 미만 → `SHORT_PERIOD`(S3.3), 기타 비율 ≥ 0.3 → `HIGH_OTHER`(S3.6), 제외·건너뛴 건수 합 > 0 → `EXCLUDED_ROWS`(S2.10, S2.14, S2.16).
10. **noticeMessage** 문구:
    - SHORT_PERIOD: "기간이 짧아 정기결제는 서비스 이름으로만 찾았어요."
    - HIGH_OTHER: "분류하지 못한 지출이 많아요. 계좌 이체·개인 송금은 기타로 분류돼요."
    - EXCLUDED_ROWS: "입금 {income}건, 취소 {cancelled}건, 읽지 못한 행 {unreadable}건은 분석에서 뺐어요." (0건 항목은 문장에서 뺀다)

### 테스트
- 직접 만든 거래 배열 + fixture를 정규화한 결과(`tests/fixtures/README.md` 기대값) 둘 다 쓴다.
- 같은 카페 주 2~3회 → 정기결제 아님(S3.5). 넷플릭스 3개월 → pattern(S3.5). `short-period.csv` → pattern 없음 + SHORT_PERIOD(S3.3).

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

- Claude를 호출하지 마라. 이유: 분류·요약 호출은 claude-service step의 범위다. 여기서는 분류 결과를 입력으로 받는다.
- 금액 계산에 부동소수 누적 오차를 남기지 마라. 이유: 원 단위 정수여야 한다. ratio만 소수.
- 기존 테스트를 깨뜨리지 마라.
