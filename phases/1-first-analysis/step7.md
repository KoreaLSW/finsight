# Step 7: dashboard-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/UI_GUIDE.md` (원칙, 컴포넌트의 카드·버튼·파일 업로드 영역, 레이아웃)
- `/docs/USER_FLOWS.md` (3장 사용자 상태 표, J2 S2.1~S2.5·S2.20~S2.24, J4 S4.1, S5.1, S5.13, S6.4, S7.1, 5장)
- `/docs/ARCHITECTURE.md` (패턴, 데이터 흐름의 스트림 이벤트)
- `src/app/api/analyses/route.ts`, `src/services/analyses.ts`, `src/lib/plan/`, `src/lib/file/validate.ts`, `src/lib/format.ts`, `src/lib/errors.ts`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

### 1. 스트림 읽기 `src/lib/analysis/stream-client.ts` (TDD)
```ts
export async function readAnalysisStream(body: ReadableStream<Uint8Array>, onEvent: (e: AnalysisStreamEvent) => void): Promise<void>;
```
청크가 줄 중간에서 끊기거나 한 청크에 여러 줄이 와도 이벤트를 정확히 하나씩 넘긴다. 빈 줄은 무시한다.

### 2. 대시보드 페이지 `src/app/dashboard/page.tsx` (서버 컴포넌트)
- 로그인 사용자의 `getPlanContext` → `getPlanState`, 분석 목록(`id, created_at, file_name, transaction_count`, `result`의 period·totals.spending만 선택, 최신순)을 조회한다.
- 위에서부터: 상태 영역 → 업로드 영역(또는 업로드 불가 카드) → 분석이 0개면 빈 상태, 있으면 목록.

### 3. 컴포넌트 `src/components/dashboard/`
- `PlanStatus`: `planStatusMessage(state)`의 문구와 경고. 구독하기·구독 관리 버튼은 넣지 않는다(Phase 2).
- `EmptyState` (S2.1): 3단계 안내(내려받기 → 올리기 → 결과), `/guide`("내역 받는 법")·`/demo`("샘플 결과 보기") 링크.
- `UploadDropzone` (client):
  - 드래그앤드롭 + 클릭 선택 + 키보드(Tab 포커스, Enter·Space로 선택). `accept=".csv,.xlsx,.xls"`. 영역 안에 형식과 한도(CSV·xlsx·xls, 5MB, 1,000건)를 적는다.
  - 선택 즉시 `validateFileMeta`로 검사하고 실패 문구를 영역 아래에 보여준다 (S2.4, S2.5).
  - 업로드 중 단계 문구: 응답 전 "파일 읽는 중" → stage 이벤트에 따라 "열 구성 확인 중" → "분류 중" → "요약 작성 중" (S2.2).
  - 처리 중에는 영역을 비활성화하고(S2.21) `beforeunload` 확인 창을 건다(S2.20).
  - 응답 처리: 401 → `/login?next=/dashboard`로 이동(S2.24). 402·429 → 문구 표시 후 `router.refresh()`. 그 외 JSON 에러 → `error.message` 표시. `done` → `/dashboard/analyses/<id>`로 이동. `error` 이벤트 → `error.message` 표시.
  - 영역 바로 아래에 항상 "원본 파일은 저장되지 않습니다".
- `UploadBlocked`: 업로드할 수 없는 상태(free_exhausted, limit_reached, past_due)에서 업로드 영역 자리에 상태 문구를 담은 카드. 버튼은 Phase 2에서 추가한다 (S5.1, S5.13, S6.4).
- `AnalysesList` (S4.1, S7.1): 행마다 기간(시작~끝), 파일명, 총 지출(`formatKRW`), 분석일(`formatDateKST`), 결과 링크, 삭제 버튼(확인 창 → `DELETE /api/analyses/<id>` → `router.refresh()`).
- 파일명·가맹점명은 텍스트로만 렌더링한다.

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
   - UI_GUIDE의 안티패턴 표에 걸리는 스타일이 없는가?
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 구독하기·구독 관리 버튼과 `/api/checkout`·`/api/portal` 호출을 넣지 마라. 이유: Phase 2 plan-ui step의 범위다.
- `/guide`, `/demo` 페이지를 만들지 마라. 이유: Phase 3의 범위다. 링크만 둔다.
- 결과 페이지(`/dashboard/analyses/[id]`)를 만들지 마라. 이유: 다음 step의 범위다.
- 클라이언트 컴포넌트에서 `src/services/`를 import하지 마라. 이유: CLAUDE.md CRITICAL 서버 전용 규칙.
- hex 색상을 직접 쓰지 마라. 이유: UI_GUIDE.
- 기존 테스트를 깨뜨리지 마라.
