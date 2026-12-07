# Step 8: result-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/UI_GUIDE.md` (차트 표와 규칙, 색상 변수, 컴포넌트)
- `/docs/USER_FLOWS.md` (J3 S3.1~S3.10, S2.23, S4.3, S7.1)
- `/docs/ARCHITECTURE.md` (`AnalysisResult`, 패턴: 결과 컴포넌트는 `AnalysisResult`만 props로)
- `/docs/ADR.md` (ADR-009)
- `src/lib/analysis/notices.ts`, `src/lib/plan/`, `src/lib/format.ts`, `src/services/analyses.ts`, `src/components/dashboard/`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

1. `recharts`를 설치한다.
2. **저장 결과 검증** `src/lib/analysis/stored-result.ts` (TDD): `parseStoredResult(json: unknown): AnalysisResult | null` — zod로 `schemaVersion: 1` 구조를 검증하고, 모르는 버전이나 잘못된 구조면 null (S4.3).
3. **결과 페이지** `src/app/dashboard/analyses/[id]/page.tsx` (서버 컴포넌트)
   - 사용자 세션 클라이언트(RLS)로 조회. 없거나 `parseStoredResult`가 null이면 `notFound()` (S3.8). 404 문구 "분석을 찾을 수 없어요" + 대시보드 링크.
   - 상단: 기간·파일명·분석일, 삭제 버튼(client: 확인 창 → `DELETE` → `/dashboard`로 이동, S7.1).
   - 사용자 상태가 `free_exhausted`면 상단에 "무료 분석을 모두 사용했어요. 구독하면 계속 분석할 수 있어요" (S2.23; 구독 버튼은 Phase 2).
   - 본문은 `<ResultView result={...} />`.
4. **결과 컴포넌트** `src/components/result/` — 모두 `result: AnalysisResult`(또는 그 일부)만 props로 받는다. DB·세션·라우터에 접근하지 않는다(`/demo`와 랜딩이 재사용).
   - `ResultView`: S3.1 순서로 아래를 배치.
   - `StatTiles`: 총 지출, 거래 건수, 정기결제 월 합계(`recurring`의 `monthlyAmount` 합).
   - `CategoryBars`: 가로 막대, 받은 순서 그대로(이미 내림차순·기타 마지막), 막대마다 카테고리명·금액·비율 직접 표기, 단일 색 `var(--data)`, 범례 없음, 막대 끝 4px 둥글게.
   - `TrendChart`: `day`면 세로 막대, `month`면 선(2px). y축 0부터, 가로 그리드만 `var(--grid)`, 축 글자 `var(--text-muted)`, 호버 툴팁(날짜·금액). 같은 내용을 담은 시각적으로 숨긴 표(`sr-only`)를 함께 둔다 (S3.2).
   - `RecurringTable`: 가맹점·월 금액·횟수. 비어 있으면 "찾은 정기결제가 없어요" (S3.4).
   - `InsightsBlock`: 요약과 제안 목록. 둘 다 비면 "요약을 만들지 못했어요", 제안만 비면 제안 영역 숨김 (S3.7).
   - `ResultNotices`: `resultNotices` + `noticeMessage` (S3.3, S3.6, 제외 건수).
   - 360px 폭에서 라벨이 잘리지 않고 차트가 폭에 맞게 줄어든다 (S3.9). 금액은 `formatKRW`, 숫자 정렬이 필요한 표·축은 `tabular-nums`.
   - 차트 색·글자색은 CSS 변수만 쓴다(다크모드 대응).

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
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가? (화면의 숫자는 모두 저장된 집계값이나 코드 계산값인가?)
   - UI_GUIDE 차트 규칙(단일 색, 범례 없음, 이중 축 없음, 글자에 데이터 색 금지)을 지켰는가?
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 결과 컴포넌트 안에서 DB 조회·세션 확인을 하지 마라. 이유: `/demo`와 랜딩이 같은 컴포넌트를 props만으로 쓴다.
- `dangerouslySetInnerHTML`을 쓰지 마라. 이유: 가맹점명·Claude 문장은 텍스트로만 렌더링한다(USER_FLOWS 5장).
- 카테고리별로 다른 색을 쓰거나 범례를 넣지 마라. 이유: UI_GUIDE 차트 규칙.
- 기존 테스트를 깨뜨리지 마라.
