# Step 8: result-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/UI_GUIDE.md (결과 화면과 차트, 접근성)
- /docs/USER_FLOWS.md (S3.1~S3.9)
- /docs/ARCHITECTURE.md (§3 AnalysisResult, §11)
- src/lib/analysis/, src/lib/format.ts, src/components/dashboard/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. `recharts` 설치.
2. **저장 결과 읽기** `src/lib/analysis/stored-result.ts`(TDD): `parseStoredResult(json: unknown): AnalysisResult | null`. zod로 검증한다. 지금은 버전이 1뿐이므로 버전 분기를 만들지 않는다. 읽을 수 없으면 null을 돌려주고 페이지는 "이 결과를 표시할 수 없어요"를 보인다(S3.9).
3. **결과 페이지** `src/app/dashboard/analyses/[id]/page.tsx`: RLS로 조회, 없으면 `notFound()`(S3.8). 표시용 이름·분석일·삭제 버튼과 `<ResultView result={...} />`.
4. **결과 컴포넌트** `src/components/result/`: 순서와 모양은 UI_GUIDE "결과 화면과 차트" 표를 따른다(비교 행은 제외). `ResultView`, `StatTiles`, `CategoryChart`, `TrendChart`, `RecurringTable`, `Insights`, `Exclusions`.
   - 모두 `AnalysisResult`나 그 일부만 props로 받는다. `/demo`와 랜딩이 다시 쓴다.
   - 음수 카테고리와 "환불 초과"(S3.3), 비율 생략(S3.4), "추정" 배지(S3.5), 안내 문장(S3.6), 요약이 비면 "요약을 만들지 못했어요".
   - 차트마다 `<details>` 표. 360px에서 라벨이 잘리지 않게.
5. 정상·순지출 음수·정기결제 없음·요약 없음 결과를 서버 렌더링(`react-dom/server`)해 핵심 문구가 나오는지 테스트한다.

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

- 결과 컴포넌트에서 DB·세션에 접근하지 마라. 이유: `/demo`와 랜딩이 재사용한다.
- `dangerouslySetInnerHTML`을 쓰지 마라. 이유: 가맹점명과 Claude 문장은 텍스트로만 렌더링한다.
- 비교 화면을 만들지 마라. 이유: Phase 2 compare step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
