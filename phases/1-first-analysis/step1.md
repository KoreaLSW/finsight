# Step 1: transaction-normalize

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/PRD.md (분석 정확성 규칙 1~6, 13)
- /docs/ARCHITECTURE.md (§3 ColumnMapping·Transaction, §6 매핑 검증·값 의미·부호·취소·이체)
- /docs/USER_FLOWS.md (S2.2, S2.12~S2.21)
- src/lib/file/, src/lib/privacy/, tests/fixtures/README.md

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

`src/lib/normalize/`에 순수 함수로 만든다(TDD).

```ts
// parse.ts
export function parseAmount(cell: Cell): number | null;               // "12,300원", "(5,000)", "-5,000", 숫자
export function parseDate(cell: Cell, now: Date): string | null;      // YYYY-MM-DD
// dictionary.ts — 상태·거래구분 값의 의미. 모르는 값은 null
export function statusMeaning(value: string): "approved" | "cancelled" | null;
export function txTypeMeaning(value: string): "income" | "outflow" | "transfer" | "card_payment" | null;
// validate-mapping.ts
export function validateMapping(table: ParsedTable, mapping: ColumnMapping): void;   // COLUMNS_NOT_FOUND
// normalize.ts
export function normalize(table: ParsedTable, mapping: ColumnMapping, now: Date): {
  transactions: Transaction[]; excluded: Record<ExclusionReason, number>; hasUncertainTransfers: boolean;
};
```

- 날짜 형식: `2026.11.03`, `2026-11-03`, `2026/11/03`, `20261103`, 시각이 붙은 값, 엑셀 날짜 숫자, 연도 없는 `11/03`(올해로 보고 미래면 작년). 유효 범위는 ARCHITECTURE §6.
- 부호·취소 짝짓기·이체·`sendable` 규칙은 ARCHITECTURE §6을 그대로 구현한다. 취소 행 하나는 짝 하나에만 쓴다.
- 오류 순서: 매핑 검증 → 모르는 상태·구분 값이나 읽을 수 없는 행 20% 초과는 `AMBIGUOUS_FILE` → 거래 없음 `NO_TRANSACTIONS` → 400일 초과 `PERIOD_TOO_LONG`. 비어 있는 상태·구분 셀은 모르는 값으로 보지 않는다.
- 사람이 정한 매핑으로 fixture를 정규화해 README 기대값과 비교한다. 경계: 읽을 수 없는 행 정확히 20%, 기간 400일·401일, 짝 없는 양수·음수 취소.
- `now`는 인자로만 받고 실행 환경의 시간대에 의존하지 않는다.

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

- 매핑을 추론하거나 Claude를 호출하지 마라. 이유: claude-service step의 범위다.
- 사전에 없는 값을 추측해 처리하지 마라. 이유: 틀린 금액보다 오류가 낫다(PRD 규칙 5).
- 합계·카테고리를 계산하지 마라. 이유: 다음 step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
