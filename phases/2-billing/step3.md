# Step 3: compare

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/PRD.md (F8, 분석 정확성 규칙 14·15)
- /docs/USER_FLOWS.md (§3, S3.10~S3.16)
- /docs/ARCHITECTURE.md (§3 AnalysisComparison, §11 지난 분석 비교)
- /docs/ADR.md (ADR-014)
- /docs/UI_GUIDE.md (결과 화면의 지난 분석 비교·비교 잠금)
- src/lib/analysis/, src/lib/plan/state.ts, src/components/result/, src/app/dashboard/analyses/[id]/page.tsx

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **비교 계산** `src/lib/analysis/compare.ts`(TDD, 순수 함수)
   ```ts
   export interface ComparisonCandidate { id: string; createdAt: string; displayName: string; source: "card" | "bank"; period: { start: string; end: string } }
   export function comparisonCandidates(current: ComparisonCandidate, all: ComparisonCandidate[]): ComparisonCandidate[];
   export function pickBase(current: ComparisonCandidate, candidates: ComparisonCandidate[], requestedId?: string): ComparisonCandidate | null;
   export function compareAnalyses(base: AnalysisResult, current: AnalysisResult): AnalysisComparison;
   ```
   - 후보: `period.end < current.period.start`인 다른 분석. 정렬은 같은 종류 먼저, 그다음 종료일이 늦은 순, 같으면 최근에 분석한 순(S3.11).
   - 기본 대상: 요청 ID가 후보에 있으면 그것, 아니면 같은 종류의 첫 후보, 없으면 null(S3.13, S3.16).
   - 기준: 기간 일수 차이 3일 이하 `total`, 4일 이상 `daily_average`(S3.12). 하루 평균은 값마다 반올림한 뒤 증감을 계산한다. 합계의 하루 평균은 총액에서 직접 구한다(카테고리 평균의 합과 1원 단위로 다를 수 있다).
   - 정기결제 변화(S3.14, PRD 규칙 15): 가맹점명으로 맞춘다. 둘 중 하나라도 60일 미만이면 `pattern` 항목의 유무 차이를 빼고 안내를 넣는다. 항목이 없는 쪽이 28일 미만이면 전부 뺀다.
   - 테스트 경계: 3일·4일, 27일·28일, 59일·60일, 하루 차이로 겹치는 기간, 카드 대 은행, 환불로 음수인 카테고리, 순지출 0.
2. **이용 가능 판정** `src/lib/plan/compare-access.ts`(TDD): `canCompare(state: PlanState): boolean`. `active`·`cancel_scheduled`·`limit_reached`만 true.
3. **결과 페이지**: 서버에서 상태를 판정한다. 가능하면 후보의 메타데이터만 조회하고 고른 분석 하나의 `result`를 읽어 `parseStoredResult`를 거쳐 비교한다. 잠긴 상태면 비교용 조회를 하지 않는다. `?compare=`가 UUID가 아니면 없는 것으로 본다.
4. **컴포넌트** `src/components/result/`
   - `Comparison`: `AnalysisComparison`만 props로 받는다(`/demo`가 재사용). 모양은 UI_GUIDE 표를 따르고 증감은 `formatDeltaKRW`로 표시한다. 정기결제 제목은 "새로 보여요"·"보이지 않아요".
   - `ComparisonPicker`(client): `<select>`로 `?compare=`를 바꾼다. 자동으로 고른 대상이 없으면 "비교할 분석을 골라 주세요"(S3.13).
   - `ComparisonLocked`: 기능 소개, `/demo` 링크, 구독하기. 결제 실패면 구독 관리(S3.15).
5. **렌더링 테스트**: 잠긴 상태의 페이지 출력에 비교 숫자가 없음, 하루 평균 안내, 후보 없음 문구.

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
3. 결과에 따라 `phases/2-billing/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- Claude를 호출하지 마라. 이유: 비교는 코드 계산만 쓴다(ADR-014).
- 비교 결과를 DB에 저장하거나 API를 새로 만들지 마라. 이유: 화면을 그릴 때 계산한다.
- 잠긴 사용자에게 실제 비교 값을 흐리게 가려 보내지 마라. 이유: 개발자 도구로 볼 수 있다.
- 정기결제를 "해지했어요"·"가입했어요"로 단정하지 마라. 이유: 파일에 없다는 사실만 알 수 있다.
- 기존 테스트를 깨뜨리지 마라.
