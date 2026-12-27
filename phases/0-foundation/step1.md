# Step 1: domain-fixtures

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§3 핵심 타입, §6 파일 처리와 개인정보 규칙)
- /docs/USER_FLOWS.md (J2, §5, §6 에러 코드)
- /docs/PRD.md (분석 정확성 규칙)
- /docs/ADR.md (ADR-005, ADR-011)
- package.json, vitest 설정, src/lib/format.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **타입** `src/types/index.ts`: ARCHITECTURE §3의 타입을 그대로 옮기고 아래를 더한다.
   ```ts
   export type Cell = string | number | null;
   export interface ParsedTable { header: string[]; rows: Cell[][]; ignoredSheets: number }
   export interface MerchantClass { category: Category; subscriptionService: boolean }
   export type AnalysisCore = Omit<AnalysisResult, "insights">;
   ```
2. **에러** `src/lib/errors.ts`(TDD): USER_FLOWS §6 표의 모든 코드·HTTP·문구를 글자 그대로 옮긴다.
   ```ts
   export type ErrorCode = /* §6의 모든 코드 */;
   export const ERRORS: Record<ErrorCode, { status: number; message: string }>; // "스트림" 코드는 status 200
   export class AppError extends Error { constructor(code: ErrorCode, params?: { n?: number; date?: string; time?: string }) }
   export function toErrorBody(err: AppError, opts?: { freeUser?: boolean }): { code: ErrorCode; message: string };
   ```
   `freeUser`이고 파일·분석 실패 코드(UNSUPPORTED_FILE부터 AI_UNAVAILABLE까지)면 문구 뒤에 " 무료 횟수는 차감되지 않았어요."를 붙인다. `AppError.message`에는 코드만 넣는다(셀 값이 로그에 섞이지 않게).
3. **SheetJS**: `https://cdn.sheetjs.com/`에서 최신 버전을 확인해 tarball을 버전 고정으로 설치한다. `tsx`를 devDependency로 설치한다.
4. **합성 파일** `tests/fixtures/`: 생성 스크립트 `generate.ts`(결정적, 무작위 값 없음)와 결과 파일을 커밋한다. 아래 사례를 모두 담는다.

   | 파일 | 담을 사례 | 시나리오 |
   |---|---|---|
   | card-utf8.csv | 상단 안내 행, 반복 헤더, 합계 행, 3개월(60일 이상), 매달 같은 금액 결제, 같은 카페 잦은 방문, 할부, 해외 결제(외화 열 + 원화 열) | S2.1, S2.4, S2.18, S2.19, S3.5 |
   | card-refund.csv | 음수 환불, 취소된 승인과 짝 취소 행, 짝 없는 취소 행 | S2.16, S2.17 |
   | card-net-negative.csv | 환불이 지출보다 많음 | S2.16, S3.3, S3.4 |
   | card-one-month-a.csv, card-one-month-b.csv | 이어지는 두 달, 각 한 달. 카테고리 증감과 구독 서비스 추가가 있음 | S3.6, S3.10, S3.14 |
   | bank-cp949.csv | CP949, 출금·입금 두 열, 급여, 본인 계좌 이체, 카드대금 납부, 개인 이름 송금 | S2.2, S2.20, S2.21 |
   | bank-single.xlsx | 금액 한 열(음수 = 출금), 거래구분 열 | S2.2 |
   | bank-html.xls | HTML 표 형식 xls | S2.3 |
   | multi-sheet.xlsx | 같은 헤더의 국내·해외 시트 + 구성이 다른 안내 시트 | S2.5 |
   | encrypted.xlsx, corrupt.xlsx, unsupported.pdf, empty.csv, header-only.csv | 각 오류 | S2.7~S2.10 |
   | rows-1000.csv, rows-1001.csv | 거래 수 경계 | S2.11 |
   | not-transactions.csv | 거래내역이 아닌 표 | S2.12 |
   | ambiguous.csv | 사전에 없는 상태 값, 읽을 수 없는 행 20% 초과 | S2.13 |
   | income-only.csv, period-too-long.csv | 입금만 / 400일 초과 | S2.14, S2.15 |
   | privacy.csv | 헤더·셀에 가짜 카드번호·전화번호·이메일·이름 | 개인정보 규칙 |

   `README.md`에 파일별 시나리오와 기대값(순지출, 제외 건수, 기간 등)을 적는다. `generate.test.ts`로 두 번 생성해도 셀 값이 같은지 확인한다. 4MiB 초과 파일은 커밋하지 말고 테스트에서 메모리로 만든다.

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
3. 결과에 따라 `phases/0-foundation/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- npm 레지스트리의 `xlsx`를 설치하지 마라. 이유: 갱신이 멈춰 있다(ADR-005).
- 파싱·정규화 로직을 만들지 마라. 이유: Phase 1의 범위다.
- 실제 거래내역·카드번호·사람 이름을 넣지 마라. 이유: 합성 데이터만 허용한다.
- 기존 테스트를 깨뜨리지 마라.
