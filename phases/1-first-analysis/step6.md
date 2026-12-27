# Step 6: analyses-api

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§4 RPC, §5 분석 요청 흐름, §7, §9 측정 기록)
- /docs/USER_FLOWS.md (J2 전체, S3.8, S4.2, §6)
- /docs/ADR.md (ADR-007, ADR-008, ADR-009)
- src/lib/, src/services/claude/, src/services/supabase/, supabase/migrations/, tests/db/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **파이프라인** `src/services/analysis-pipeline.ts`(TDD, 의존성 주입): ARCHITECTURE §5의 7~11단계.
   ```ts
   export function runPipeline(table: ParsedTable, deps: { claude: ClaudeCalls; record: CallContext["record"]; now: () => Date; deadline: number;
     onStage: (s: "mapping" | "classifying" | "summarizing") => void }): Promise<{ displayName: string; result: AnalysisResult }>;
   ```
2. **DB 래퍼** `src/services/analyses.ts`(TDD, 모킹): RPC 호출, 이용 상태 조회(`getMyPlanState`), 본인 결과 삭제.
3. **`POST /api/analyses`**: §5의 순서를 그대로 구현한다. `maxDuration = 300`, 처리 상한은 요청 시작 후 270초. 처리 promise는 `@vercel/functions`의 `waitUntil`에 등록하고, 연결이 끊겨 스트림 쓰기가 실패해도 계속한다(S2.22).
   - `done`은 `complete_analysis`가 커밋된 뒤에만, `error`는 `fail_analysis` 뒤에 보낸다.
   - 예상하지 못한 예외는 `AI_UNAVAILABLE`로 바꾸고 원래 메시지를 로그에 남기지 않는다. 로그는 요청 ID·코드·건수만.
   - `DAILY_CLAUDE_BUDGET_KRW`가 없으면 분석을 받지 않는다(S2.31).
4. **`DELETE /api/analyses/[id]`**: 없거나 남의 결과면 똑같이 `NOT_FOUND`, 성공 204(S4.2).
5. **실측 스크립트** `scripts/measure-claude.ts`와 `npm run measure`(`tsx --conditions=react-server`): 사람이 API 키를 넣고 실행하면 `card-utf8.csv`, `bank-cp949.csv`, `rows-1000.csv`로 파이프라인을 돌려 호출별 토큰·비용·시간과 예약액 대비 비율을 `docs/ops/claude-measurements.md`에 쓴다. `--classify-model`로 분류 모델을 바꿔 비교하고 단가표에 없는 모델은 거절한다. DB는 쓰지 않는다. **이 step에서는 실행하지 말고** 테스트에서 가짜 클라이언트로만 확인한다.
6. **테스트**: J2 시나리오 ID별로 상태 코드·이벤트 순서·RPC 호출 여부. 특히 사전 검사 실패 시 Claude 미호출, 실패 시 저장·차감 없음, 요청 ID 재전송(S2.24), 완료 RPC 실패 시 `done`을 보내지 않음.

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
npm run test:db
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

- 결과 저장·차감·정산을 여러 호출로 나누지 마라. 이유: `complete_analysis` 트랜잭션 하나로만 한다.
- 원본·행·거래를 DB·로그에 남기지 마라. 이유: CLAUDE.md CRITICAL.
- 조회용 GET API를 만들지 마라. 이유: 서버 컴포넌트가 직접 조회한다.
- 기존 테스트를 깨뜨리지 마라.
