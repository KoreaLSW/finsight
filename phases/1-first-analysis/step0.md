# Step 0: file-reading

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ARCHITECTURE.md` (데이터 흐름 1~3, 핵심 타입)
- `/docs/USER_FLOWS.md` (S2.4~S2.12, 6장 에러 코드)
- `/docs/ADR.md` (ADR-006)
- `src/types/index.ts`, `src/lib/errors.ts`
- `tests/fixtures/README.md`와 `tests/fixtures/` 파일들

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

`src/lib/file/` 아래에 순수 함수로 만든다. 모든 함수는 테스트를 먼저 작성한다(TDD). 테스트는 `tests/fixtures/` 파일을 읽어 쓰고, 테스트 이름에 시나리오 ID를 넣는다(예: `it("S2.6 암호 걸린 엑셀은 ENCRYPTED_FILE")`).

```ts
// validate.ts — 브라우저와 서버가 함께 쓴다. Node 전용 API(Buffer, fs 등) 금지
export const MAX_FILE_BYTES = 5 * 1024 * 1024;
export const ACCEPTED_EXTENSIONS = [".csv", ".xlsx", ".xls"] as const;
export const MAX_DATA_ROWS = 1000;
export function validateFileMeta(name: string, size: number): void; // AppError UNSUPPORTED_FILE | FILE_TOO_LARGE

// read.ts — 서버 전용
export function readTable(name: string, bytes: Uint8Array): ParsedTable;
export function detectHeaderRow(rows: Cell[][]): number | null;

// mask.ts
export function maskForMapping(table: ParsedTable, sampleSize?: number): { header: string[]; samples: string[][] };
```

### `readTable` 규칙
1. `validateFileMeta` 통과 후 내용을 판별한다: xlsx(ZIP 시그니처), xls(CFB 시그니처 또는 HTML 텍스트), csv(텍스트, NUL 바이트 없음). 확장자와 내용이 맞지 않거나 SheetJS가 읽지 못하면 UNREADABLE_FILE (S2.7).
2. CFB 컨테이너 안에 `EncryptionInfo` 또는 `EncryptedPackage` 스트림이 있으면 ENCRYPTED_FILE (S2.6). SheetJS 오류 문구에 의존하지 말고 직접 확인한다.
3. CSV: BOM을 제거하고 `new TextDecoder("utf-8", { fatal: true })`로 디코딩, 실패하면 `new TextDecoder("euc-kr")` (S2.9). 디코딩한 문자열을 SheetJS로 읽되 모든 셀을 문자열 그대로 둔다(숫자·날짜 자동 변환 금지).
4. 엑셀: 숫자 셀은 number(날짜 셀은 엑셀 날짜 숫자 그대로), 문자열은 string, 빈 셀은 null.
5. 시트는 순서대로 보며 헤더가 탐지되는 첫 시트를 쓴다 (S2.11).
6. `detectHeaderRow`: 날짜 키워드(일자, 일시, 날짜, 거래일, 이용일) 중 하나와 금액 키워드(금액, 출금, 입금, 결제) 중 하나를 모두 포함하는 첫 행. 없으면 비어 있지 않은 셀이 3개 이상인 첫 행. 그것도 없으면 null. 탐지 범위는 앞 30행.
7. 헤더를 어느 시트에서도 못 찾거나 데이터 행이 0개면 EMPTY_FILE (S2.8).
8. 데이터 행 = 헤더 다음 행 중 비어 있지 않은 셀이 2개 이상인 행. 헤더와 같은 행(반복 헤더)은 뺀다 (S2.10). 합계 행 등은 여기서 지우지 않는다(정규화 step에서 날짜로 거른다).
9. 데이터 행이 `MAX_DATA_ROWS`를 넘으면 `new AppError("TOO_MANY_ROWS", { n })` (S2.12). n은 실제 데이터 행 수가 아니라 판정에 필요한 만큼 센 값이어도 된다 — 단 1,001 이상임은 정확해야 한다. 큰 파일 방어를 위해 SheetJS 읽기 행 수를 제한한다(예: `sheetRows`).

### `maskForMapping` 규칙
- 데이터 행 앞에서 `sampleSize`(기본 5)개를 샘플로 쓴다. 모든 셀을 문자열로 바꾸고 숫자 `0-9`를 모두 `0`으로 바꾼다(형태는 남기고 값은 가린다). 헤더는 그대로.
- 테스트: `card-utf8.csv` 샘플에 카드번호·금액·날짜의 원래 숫자가 하나도 남지 않는다.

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

- Claude를 호출하지 마라. 이유: 컬럼 매핑은 claude-service step의 범위다.
- 날짜·금액 해석을 하지 마라. 이유: transaction-normalize step의 범위다.
- 파일 내용이나 셀 값을 `console`에 출력하지 마라. 이유: CLAUDE.md 원본 비저장 규칙(로그 포함).
- npm 레지스트리의 `xlsx`를 설치하지 마라. 이유: ADR-006.
- 기존 테스트를 깨뜨리지 마라.
