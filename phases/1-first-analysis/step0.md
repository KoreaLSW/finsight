# Step 0: file-reading

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§6 구조 상한·헤더 탐지·컬럼 추론 입력·가맹점명 정제)
- /docs/USER_FLOWS.md (S2.1~S2.11)
- /docs/ADR.md (ADR-004, ADR-005)
- src/types/index.ts, src/lib/errors.ts, tests/fixtures/README.md

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

순수 함수로 만든다. 전부 TDD이고 `tests/fixtures/` 파일로 테스트한다.

```ts
// src/lib/file/limits.ts   — ARCHITECTURE §6 구조 상한 상수. 브라우저에서도 import한다
// src/lib/file/validate.ts — 브라우저와 서버 공용(Node 전용 API 금지)
export function validateFileMeta(name: string, size: number): void;            // UNSUPPORTED_FILE | FILE_TOO_LARGE
// src/lib/file/read.ts
export function readTable(name: string, bytes: Uint8Array): ParsedTable;
// src/lib/privacy/mapping-input.ts
export interface ColumnStats { nonEmpty: number; numeric: number; date: number; hasNegative: boolean; unique: number }
export function buildMappingInput(table: ParsedTable): { header: string[]; samples: string[][]; stats: ColumnStats[] };
export function countTextColumnUniques(table: ParsedTable): number;            // §7의 N
// src/lib/privacy/merchant.ts
export function cleanMerchant(raw: string): string;                            // 숫자열·이메일·전화 제거, 60바이트 절단
// src/lib/privacy/display-name.ts
export function makeDisplayName(source: "card" | "bank", period: { start: string; end: string }): string;
```

- 확장자와 실제 내용(ZIP·CFB·HTML·텍스트)을 함께 확인한다. 암호 파일은 CFB의 `EncryptionInfo`·`EncryptedPackage` 스트림으로 판별한다(S2.8).
- xlsx 압축 해제 합계는 SheetJS로 읽기 **전에** ZIP 중앙 디렉터리의 크기로 확인하고, 시트·열·셀·원시 행 상한 초과는 `UNREADABLE_FILE`(S2.9). 선언된 크기를 속인 파일도 상한을 넘겨 풀지 않게 한다.
- CSV 셀은 자동 변환 없이 문자열로 둔다. 엑셀 날짜 셀은 날짜 숫자 그대로 둔다.
- 같은 정규화 헤더의 시트는 합치고 나머지는 `ignoredSheets`로 센다(S2.5). 빈 행·반복 헤더·합계·안내 행은 세지 않는다(S2.4).
- 1,000행은 통과, 1,001행은 `TOO_MANY_ROWS`와 정확한 건수(S2.11).
- `privacy.csv`로 `buildMappingInput` 결과에 원본 숫자·한글·이메일이 남지 않는지, 헤더 위 안내 행이 들어가지 않는지 테스트한다.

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

- `sheetRows` 등으로 행을 잘라 읽지 마라. 이유: 일부만 분석한 결과가 나온다(CLAUDE.md CRITICAL).
- 날짜·금액의 의미를 해석하지 마라. 이유: 다음 step의 범위다. 열 통계를 위한 모양 판별만 한다.
- 셀 값을 로그·오류 메시지·스냅샷에 남기지 마라. 이유: 원본 비저장 규칙.
- 기존 테스트를 깨뜨리지 마라.
