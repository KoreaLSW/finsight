# Step 1: transaction-normalize

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ARCHITECTURE.md` (핵심 타입 `ColumnMapping`, `Transaction`)
- `/docs/USER_FLOWS.md` (S2.10, S2.13~S2.18)
- `src/types/index.ts`, `src/lib/errors.ts`
- `src/lib/file/` (이전 step의 `readTable`)
- `tests/fixtures/README.md`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

`src/lib/transactions/normalize.ts` (TDD, 테스트 이름에 시나리오 ID):

```ts
export function parseAmount(cell: Cell): number | null;
export function parseDate(cell: Cell, now: Date): string | null; // "YYYY-MM-DD"
export function normalizeTransactions(table: ParsedTable, mapping: ColumnMapping, now: Date): {
  transactions: Transaction[]; // 지출은 양수, 취소 상계분은 음수
  excluded: { income: number; cancelled: number; unreadable: number };
};
```

### 규칙
1. **매핑 검증**: 모든 열 번호가 `header` 범위 안이고 date·merchant·금액 열이 서로 다르지 않으면 `AppError("COLUMNS_NOT_FOUND")` (S2.13).
2. **parseAmount**: `"12,300원"` → 12300, `"(5,000)"` → -5000, `"-5,000"` → -5000, `"  8,000 "` → 8000, number → 반올림한 정수. 빈 값, `"-"`, 숫자가 아닌 문자열 → null.
3. **parseDate** (S2.17): `"2026.11.03"`, `"2026-11-03"`, `"2026/11/03"`, `"20261103"`, `"2026-11-03 14:22"`, 엑셀 날짜 숫자(1900 날짜 체계), 연도 없는 `"11/03"`·`"11.03"`. 연도가 없으면 `now`의 Asia/Seoul 기준 연도로 보고, 그 결과가 `now`보다 미래면 전년도. 해석할 수 없으면 null.
4. **행 처리 순서**:
   1. 날짜가 null이면 `unreadable` (합계·소계 행 포함, S2.10).
   2. `status` 열 값에 "취소"가 들어 있으면 `cancelled` (S2.16).
   3. 금액
      - `single`: 값이 null이면 `unreadable`. `directionColumn`이 있으면 값에 "입금"이 들어간 행은 `income`, 나머지는 지출. `directionColumn`이 없으면 음수는 취소 상계로 그대로 둔다(S2.16).
      - `split`: 출금액 > 0이면 지출, 아니고 입금액 > 0이면 `income`, 둘 다 없으면 `unreadable` (S2.14).
   4. 가맹점이 비어 있으면 `"(가맹점 없음)"`.
5. 양수 금액 거래가 하나도 없거나 금액 합계가 0 이하이면 `AppError("NO_SPENDING")` (S2.18).

### 테스트
- `readTable`로 fixture를 읽고, 사람이 정한 매핑(예: `card-utf8.csv` → 이용일자·가맹점명·이용금액(single)·승인구분(status), `bank-split.xlsx` → split)을 넘겨 `tests/fixtures/README.md`의 기대값(지출 합계, 제외 건수)과 비교한다.
- S2.15: `card-utf8.csv`에서 이용금액 열을 매핑하면 해외 결제·할부 건이 원화 총액으로 들어간다.
- `now`는 테스트에서 고정한다.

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

- Claude를 호출하거나 매핑을 추론하지 마라. 이유: 매핑은 claude-service step이 만든다. 이 step은 주어진 매핑을 적용만 한다.
- 집계(합계·카테고리·추이)를 하지 마라. 이유: analysis-engine step의 범위다.
- `Date`의 로컬 시간대에 의존하지 마라. 이유: 서버는 UTC로 돈다(USER_FLOWS 5장).
- 기존 테스트를 깨뜨리지 마라.
