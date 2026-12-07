# Step 1: domain-fixtures

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ARCHITECTURE.md` (핵심 타입, 데이터 흐름의 스트림 이벤트)
- `/docs/USER_FLOWS.md` (4장 J2, 6장 에러 코드)
- `/docs/ADR.md` (ADR-006 SheetJS 설치 방법, ADR-008 테스트 전략)
- 이전 step 산출물: `package.json`, Vitest 설정, `src/lib/format.ts`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

### 1. 타입 `src/types/index.ts`
ARCHITECTURE.md의 핵심 타입(`Category`, `Transaction`, `ColumnMapping`, `AnalysisResult`)을 그대로 옮기고 다음을 추가한다.
```ts
export const CATEGORIES: readonly Category[]; // 식비, 카페·간식, 쇼핑, 교통, 주거·통신, 의료·건강, 문화·여가, 교육, 기타 (이 순서)
export type Cell = string | number | null;
export interface ParsedTable { sheetName: string; headerRowIndex: number; header: string[]; rows: Cell[][] } // rows = 헤더 다음 데이터 행
export interface MerchantClass { category: Category; isSubscription: boolean }
export type AnalysisCore = Omit<AnalysisResult, "insights">;
export interface InsightsInput {
  period: { start: string; end: string };
  totalSpending: number;
  categories: { category: Category; amount: number; ratio: number }[];
  topMerchants: { merchant: string; amount: number; count: number }[]; // 상위 10
  recurring: { merchant: string; monthlyAmount: number }[];
}
export type AnalysisStage = "mapping" | "classifying" | "summarizing";
export interface ErrorBody { code: ErrorCode; message: string }
export type AnalysisStreamEvent =
  | { type: "stage"; stage: AnalysisStage }
  | { type: "done"; id: string }
  | { type: "error"; error: ErrorBody };
```

### 2. 에러 `src/lib/errors.ts` (TDD)
```ts
export type ErrorCode = /* USER_FLOWS 6장의 모든 코드 */;
export const ERRORS: Record<ErrorCode, { status: number | null; message: string }>; // "스트림" 코드는 status null
export class AppError extends Error { readonly code: ErrorCode; readonly params?: { n?: number; date?: string }; constructor(code: ErrorCode, params?: { n?: number; date?: string }) }
export function toErrorBody(err: AppError, opts?: { freeUser?: boolean }): ErrorBody;
```
- 문구는 USER_FLOWS 6장과 글자 하나까지 같아야 한다. `{n}`은 천 단위 쉼표(1,001), `{date}`는 호출자가 넘긴 문자열 그대로.
- `freeUser: true`이고 코드가 분석 실패 코드(UNSUPPORTED_FILE, FILE_TOO_LARGE, ENCRYPTED_FILE, UNREADABLE_FILE, EMPTY_FILE, TOO_MANY_ROWS, COLUMNS_NOT_FOUND, NO_SPENDING, AI_UNAVAILABLE)면 문구 뒤에 `" 무료 횟수는 차감되지 않았어요."`를 붙인다.

### 3. 사이트 상수 `src/lib/site.ts`
`export const CONTACT_EMAIL = "contact@example.com";` (출시 전에 바꾼다 — PRD 확인 필요 항목)

### 4. SheetJS 설치
ADR-006대로 SheetJS 공식 CDN 배포본의 최신 버전을 설치한다(`https://cdn.sheetjs.com/`에서 버전 확인 후 `npm i https://cdn.sheetjs.com/xlsx-<버전>/xlsx-<버전>.tgz`). `tsx`를 devDependency로 설치한다.

### 5. 합성 테스트 파일 `tests/fixtures/`
- 생성 스크립트 `tests/fixtures/generate.ts` (`npx tsx tests/fixtures/generate.ts`). 무작위 값 없이 결정적으로 만든다.
- 가맹점명은 실제 브랜드명(넷플릭스, 스타벅스 등)을 써도 된다. 개인 이름과 실제 카드번호는 금지(카드번호는 `1234-****-****-5678` 형태의 가짜).

| 파일 | 내용 | 시나리오 |
|---|---|---|
| `card-utf8.csv` | 카드 이용내역 UTF-8(BOM). 상단 조회 조건 2행, 헤더(이용일자, 카드번호, 가맹점명, 이용금액, 해외이용금액, 할부개월, 이번달결제금액, 승인구분), 3개월치 약 60건. 넷플릭스 13,500원 매월, 통신사 매월, 같은 카페 주 2~3회, 해외 결제 1건(해외이용금액 USD + 원화 이용금액), 할부 1건(이용금액 ≠ 이번달결제금액), 승인구분 '취소' 1건, 음수 금액 1건, 하단 합계 행 | S2.10, S2.15, S2.16, S3.5 |
| `card-cp949.csv` | `card-utf8.csv`와 같은 내용을 CP949로 | S2.9 |
| `bank-split.xlsx` | 은행 내역. 헤더(거래일시, 적요, 출금액, 입금액, 잔액). 날짜는 엑셀 날짜 숫자와 `"2026-11-03 14:22"` 혼합. 급여 입금, 계좌 이체, 카드대금 출금 포함 | S2.14, S2.17 |
| `bank-html.xls` | HTML 표를 .xls 확장자로 저장한 은행 내역. 중간에 헤더 행 반복 | S2.10 |
| `multi-sheet.xlsx` | 첫 시트 "안내"(문장만), 둘째 시트에 카드 내역 | S2.11 |
| `formats.csv` | 금액 `"12,300원"` `"(5,000)"` `"-5,000"` `"  8,000 "`, 날짜 `"2026.11.03"` `"20261103"` `"2026/11/03"` `"11/03"` | S2.17 |
| `short-period.csv` | 2주치 카드 내역, 넷플릭스 1건 포함 | S3.3 |
| `income-only.csv` | 입금만 있는 은행 내역 | S2.18 |
| `not-transactions.csv` | 주소록(이름, 전화, 주소 — 가짜 값) | S2.13 |
| `empty.csv`, `header-only.csv` | 0바이트 / 헤더만 | S2.8 |
| `too-many-rows.csv` | 데이터 1,001행 | S2.12 |
| `encrypted.xlsx` | 암호 걸린 엑셀 흉내: `EncryptionInfo`·`EncryptedPackage` 스트림을 가진 CFB 컨테이너(SheetJS의 CFB 유틸로 생성) | S2.6 |
| `corrupt.xlsx` | xlsx 확장자의 임의 바이트(고정값) | S2.7 |
| `unsupported.pdf` | 최소 PDF 바이트 | S2.4 |

- `tests/fixtures/README.md`: 파일별 목적, 시나리오 ID, 테스트가 확인할 기대값(예: card-utf8의 지출 합계, 입금·취소·건너뛸 행 건수, 정기결제 가맹점, 기간)을 적는다. 기대값은 생성 스크립트의 데이터에서 계산해 적는다.
- `tests/fixtures/generate.test.ts`: 모든 파일이 생성되는지, 두 번 생성해도 같은 결과인지 확인한다(xlsx의 zip 시각처럼 바이트가 달라질 수 있는 부분은 SheetJS로 다시 읽은 셀 값 비교로 대신한다).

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
3. 결과에 따라 `phases/0-foundation/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- npm 레지스트리의 `xlsx` 패키지를 설치하지 마라. 이유: 0.18.5에 알려진 취약점이 있다(ADR-006).
- 파일 파싱·정규화 로직(`src/lib/file`, `src/lib/transactions`)을 만들지 마라. 이유: Phase 1의 범위다.
- 실제 개인 거래내역이나 실제 카드번호를 넣지 마라. 이유: CLAUDE.md 테스트 데이터 규칙.
- 기존 테스트를 깨뜨리지 마라.
