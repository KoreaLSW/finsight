# Step 4: claude-service

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§6 컬럼 추론 입력, §7 Claude 호출과 비용)
- /docs/ADR.md (ADR-003, ADR-006)
- /docs/USER_FLOWS.md (S2.12, S2.21, S2.26, S3.7)
- src/types/index.ts, src/lib/privacy/, src/lib/analysis/insights.ts, src/lib/plan/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

작업 전에 공식 문서로 API 사용법을 확인한다: 구조화 출력 `https://platform.claude.com/docs/en/build-with-claude/structured-outputs`, Opus 5.6 `https://platform.claude.com/docs/en/models/opus-5-6/migration-guide`. 기억에 의존하지 마라.

1. `@anthropic-ai/sdk`, `zod`, `server-only` 설치. `src/services/env.ts`(TDD)를 만들고 `.env.example`에 ARCHITECTURE §10의 이름을 모두 적는다.
   ```ts
   export function requireEnv(name: EnvName): string;   // 호출 시점에 읽고 없으면 AppError("SERVICE_UNAVAILABLE")
   export function optionalEnv(name: EnvName): string | undefined;
   ```
2. `src/services/claude/`(TDD, 가짜 클라이언트 주입):
   ```ts
   export interface CallRecord { callKind: "columns" | "classify" | "summarize"; callSeq: number; model: string;
     inputTokens: number; outputTokens: number; cacheTokens: number; costMicroUsd: number; estimated: boolean;
     outcome: "ok" | "refusal" | "max_tokens" | "invalid_output" | "timeout" | "api_error" }
   export interface CallContext { record: (r: CallRecord) => Promise<void>; deadline: number }
   export function inferColumns(input: MappingInput, ctx: CallContext): Promise<ColumnMapping | null>;
   export function classifyMerchants(names: string[], ctx: CallContext): Promise<Record<string, MerchantClass>>;
   export function summarize(input: InsightsInput, ctx: CallContext): Promise<{ summary: string; tips: string[] }>;
   ```

- 모델 상수는 호출별로 두고 모두 `claude-opus-5-6`으로 시작한다. effort는 columns·classify `low`, summarize `medium`. `thinking`·`temperature`·`tool_choice` 강제·프리필은 보내지 않는다(400 오류).
- SDK 자동 재시도를 끄고 ARCHITECTURE §7의 재시도 1회를 직접 구현한다. 그래야 모든 호출이 장부에 남고 예약액 계산과 맞는다. 재시도도 다른 `callSeq`로 기록한다.
- 호출이 끝날 때마다 성공·실패와 관계없이 `ctx.record`를 기다린 뒤 다음으로 간다. 응답을 못 받으면 최대 비용을 `estimated: true`로 기록한다. 기록이 실패하면 추가 호출 없이 실패로 끝낸다.
- 타임아웃은 표의 값과 `deadline`까지 남은 시간 중 작은 값. 재시도 후에도 실패하면 `AI_UNAVAILABLE`.
- 요청 바이트 상한, 100개 배치, 동시 3배치, 누락 id는 기타, 알 수 없는 id는 무시.
- 요청 본문 테스트: `privacy.csv`의 원본 값이 columns 요청에, 금액·날짜가 classify 요청에, 가맹점명이 summarize 요청에 없다. 가맹점명에 지시문이 들어 있어도 JSON 데이터로만 들어간다.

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

- 테스트에서 실제 Claude를 호출하지 마라. 이유: 비용과 재현성.
- API 키가 없다고 `blocked`로 멈추지 마라. 이유: 이 step은 모킹 테스트로 검증한다.
- 요청·응답 본문을 로그에 남기지 마라. 이유: 원본 비저장 규칙.
- 기존 테스트를 깨뜨리지 마라.
