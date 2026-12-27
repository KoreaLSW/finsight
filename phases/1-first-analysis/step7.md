# Step 7: dashboard-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/USER_FLOWS.md (§3, S2.1, S2.6, S2.7, S2.22~S2.25, J4, §5)
- /docs/UI_GUIDE.md (컴포넌트, 레이아웃, 접근성)
- /docs/ARCHITECTURE.md (§5, §10, §11)
- src/services/analyses.ts, src/lib/plan/, src/lib/file/validate.ts, src/app/api/analyses/route.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **스트림 읽기** `src/lib/analysis/read-stream.ts`(TDD): `readEvents(body, onEvent)`. 줄이 청크 중간에서 끊기거나 한 청크에 여러 줄이 와도 정확히 한 번씩 넘긴다. `done`·`error` 없이 끝나면 연결 끊김으로 구분한다.
2. **대시보드** `src/app/dashboard/page.tsx`(서버 컴포넌트): 상태 배너 → 업로드(또는 불가 안내) → 지난 분석 목록(최신순, 표시용 이름·총 순지출·분석일·삭제). 분석이 없으면 3단계 안내와 `/guide`·`/demo` 링크. 환경변수가 없으면 "서비스를 준비하고 있어요" 화면.
3. **컴포넌트** `src/components/dashboard/`
   - `UploadForm`(client): 끌어놓기·클릭·키보드 선택, 선택 즉시 `validateFileMeta`, 업로드마다 `crypto.randomUUID()`, 단계 문구(UI_GUIDE), 진행 중 비활성화. `done`이면 결과로 이동, 401이면 로그인으로 이동, 나머지는 문구 표시 후 필요하면 `router.refresh()`.
   - 네트워크 오류로 끊기면 같은 요청 ID로 한 번 다시 보낸다(S2.24). `ANALYSIS_IN_PROGRESS`면 "분석 중" 안내로 바꾼다.
   - 영역 아래에 항상 "올린 파일은 저장하지 않아요", 같은 파일도 새 분석으로 차감된다는 안내(S2.25).
   - `StatusBanner`, `UploadBlocked`(무료 소진·한도 도달·결제 실패), `AnalysisList`(삭제 전 확인), 진행 중 표시(S4.3).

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

- 구독하기·구독 관리 버튼을 넣지 마라. 이유: Phase 2 plan-ui의 범위다.
- `/guide`·`/demo`·결과 페이지를 만들지 마라. 이유: 다른 step의 범위다. 링크만 둔다.
- 클라이언트 컴포넌트에서 `src/services/`를 import하지 마라. 이유: 비밀키 규칙(CLAUDE.md CRITICAL).
- 기존 테스트를 깨뜨리지 마라.
