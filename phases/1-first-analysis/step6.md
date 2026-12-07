# Step 6: analyses-api

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/CLAUDE.md` (CRITICAL 규칙 전부)
- `/docs/ARCHITECTURE.md` (데이터 흐름 [분석], 패턴의 에러·스트림 형식, DB 표)
- `/docs/USER_FLOWS.md` (J2 전체, S3.8, S5.2, S5.11, S5.13, S5.15, S7.1, 5장, 6장)
- `src/lib/file/`, `src/lib/transactions/`, `src/lib/analysis/`, `src/lib/plan/`, `src/lib/errors.ts`
- `src/services/claude.ts`, `src/services/supabase/`, `supabase/migrations/0001_init.sql`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

TDD 가드 때문에 `route.ts`도 같은 폴더에 `route.test.ts`가 먼저 있어야 편집할 수 있다.

### 1. 파이프라인 `src/lib/analysis/pipeline.ts` (TDD, 가짜 Claude 서비스 주입)
```ts
export async function runAnalysisPipeline(
  table: ParsedTable,
  deps: { claude: ClaudeService; now: () => Date },
  hooks: { onStage: (stage: AnalysisStage) => void; onUsage: (usage: ClaudeUsage) => void },
): Promise<AnalysisResult>;
```
순서: `onStage("mapping")` → `maskForMapping` → `inferColumnMapping`(null이면 COLUMNS_NOT_FOUND) → `normalizeTransactions` → `onStage("classifying")` → 고유 가맹점 `classifyMerchants` → `aggregate` → `onStage("summarizing")` → `buildInsightsInput` → `writeInsights` → `sanitizeInsights` → `AnalysisResult`. Claude 호출이 끝날 때마다 `onUsage`.

### 2. DB 접근 `src/services/analyses.ts` (TDD, Supabase 모킹)
```ts
export async function getPlanContext(userId: string): Promise<{ freeUsed: number; subscription: SubscriptionRow | null; periodCostUsd: number }>;
// periodCostUsd = active 구독의 current_period_start 이후 usage_costs.cost_usd 합 (구독이 없으면 0)
export async function insertAnalysis(userId: string, fileName: string, result: AnalysisResult): Promise<string>; // 사용자 세션 클라이언트(RLS)
export async function chargeFree(userId: string): Promise<boolean>;  // admin, rpc increment_free_usage
export async function recordCost(userId: string, costUsd: number, outcome: string): Promise<void>; // admin
export async function deleteAnalysis(id: string): Promise<boolean>; // 사용자 세션 클라이언트(RLS), 지운 행이 없으면 false
```

### 3. `POST /api/analyses` (`src/app/api/analyses/route.ts`)
- `export const maxDuration`을 둔다(값은 Vercel 공식 문서의 플랜별 최대값을 확인해 정하고 주석으로 근거를 적는다).
- **사전 검사 (일반 JSON 에러 응답)**: 세션 없음 → 401 UNAUTHORIZED. `getPlanContext` → `getPlanState` → `checkCanAnalyze` 실패 → 402/429 (파일을 읽기 전에 판정, S5.2·S5.13). multipart `file` → `validateFileMeta` → `readTable` → 415/413/422 (S2.4~S2.8, S2.12). 이 단계에서는 Claude를 호출하지 않는다.
- **스트림** (`Content-Type: application/x-ndjson`, 한 줄에 `AnalysisStreamEvent` 하나): 파이프라인 단계 이벤트 → 성공 시 `insertAnalysis` → `chargesFree`면 `chargeFree` → `{type:"done", id}` (S2.2). 실패 시 `{type:"error"}` (S2.13, S2.18, S2.19). 예상하지 못한 오류는 AI_UNAVAILABLE로 보낸다.
- 무료 사용자(`chargesFree: true`)의 분석 실패 에러는 `toErrorBody(err, { freeUser: true })` (USER_FLOWS 5장).
- 저장과 차감은 마지막에 함께 한다. 실패하면 저장·차감하지 않는다 (S2.19, S2.20).
- Claude를 한 번이라도 호출했으면 성공·실패와 관계없이 마지막에 `recordCost(합계 비용, "success" 또는 에러 코드)` (ADR-010).
- 클라이언트 연결이 끊겨 스트림 쓰기가 실패해도 처리를 계속한다(쓰기 오류를 잡아 무시) (S2.20).
- 로그: `{ event: "analysis", outcome, rows }`처럼 코드와 건수만. 파일명·가맹점명·셀 값 금지.

### 4. `DELETE /api/analyses/[id]`
세션 없음 → 401. `deleteAnalysis`가 false → 404 NOT_FOUND(남의 분석과 없는 분석을 구분하지 않음, S3.8). 성공 → 204 (S7.1).

### 5. 테스트 (서비스는 모킹, 파일은 fixture)
- S2.2 스트림 이벤트 순서(mapping → classifying → summarizing → done)와 insert·chargeFree 호출.
- S2.4·S2.5·S2.6·S2.8·S2.12: 상태 코드, Claude 미호출.
- S2.13·S2.18·S2.19: error 이벤트, insert·chargeFree 미호출, recordCost 호출.
- S5.2·S5.13: 402/429, 파일 미독해.
- S5.11: 구독자는 chargeFree 미호출.
- 무료 사용자 실패 문구 접미사.
- DELETE 401/404/204.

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

- 원본 파일, `ParsedTable`, `Transaction[]`을 DB·스토리지·로그에 남기지 마라. 이유: CLAUDE.md CRITICAL 원본 비저장.
- 조회용 GET API를 만들지 마라. 이유: 조회는 서버 컴포넌트가 직접 한다(ARCHITECTURE 패턴).
- 무료 횟수를 분석 시작 시점에 차감하지 마라. 이유: 실패 시 차감하지 않는다(PRD 결제, S2.19).
- 기존 테스트를 깨뜨리지 마라.
