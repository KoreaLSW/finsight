# Step 0: demo-guide

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/USER_FLOWS.md` (S1.12, S1.13, S2.3, 7장)
- `/docs/ARCHITECTURE.md` (패턴: 결과 컴포넌트 재사용)
- `/docs/UI_GUIDE.md`
- `src/components/result/`, `src/lib/analysis/stored-result.ts`, `src/lib/analysis/insights.ts`, `src/services/supabase/server.ts`(`getUser`)

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

1. **샘플 결과** `src/lib/demo/sample-result.ts` (TDD — `sample-result.test.ts` 먼저)
   - `export const SAMPLE_RESULT: AnalysisResult` — 약 2개월치 가상의 카드 지출(총 120만 원 안팎). 정기결제(넷플릭스, 통신비, 헬스장 등 3~4개, `source: "pattern"`), 여러 카테고리, 요약·제안 문장(숫자 없음).
   - 테스트: `parseStoredResult(SAMPLE_RESULT)`가 통과, 카테고리 합 = 총 지출, 비율 합 ≈ 1, 추이 합 = 총 지출, `sanitizeInsights`를 거쳐도 바뀌지 않음.
2. **`/demo`** `src/app/demo/page.tsx` (S1.12)
   - 로그인 없이 볼 수 있다. 상단에 "가상의 데이터로 만든 예시예요" 안내.
   - 본문은 `<ResultView result={SAMPLE_RESULT} />`.
   - 하단 "내 파일로 분석해 보기" → 비로그인 `/login`, 로그인 `/dashboard`.
3. **`/guide`** `src/app/guide/page.tsx` (S1.13)
   - 카드 이용내역 받기, 은행 거래내역 받기: 일반 절차만(홈페이지나 앱에서 로그인 → 이용내역·거래내역 조회 → 기간 선택 → 엑셀 또는 CSV로 저장).
   - 암호 걸린 엑셀 풀기: 엑셀에서 암호를 입력해 연 뒤, 암호를 지우고 다시 저장하는 방법.
   - 올릴 수 있는 파일: CSV·xlsx·xls, 5MB, 거래 1,000건(넘으면 기간을 나눠 받기), 한 번에 1개.
   - 하단 "파일을 받았다면 올려 보세요" → `/dashboard`.
4. 두 페이지에 metadata(title, description)를 둔다.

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
3. 결과에 따라 `phases/3-acquisition/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 특정 카드사·은행의 메뉴 경로를 쓰지 마라. 이유: 확인되지 않은 정보다. 기관별 경로는 출시 전에 사람이 확인해 추가한다(USER_FLOWS S1.13).
- `/demo`에서 Claude를 호출하거나 DB를 조회하지 마라. 이유: 샘플은 정적 데이터다(USER_FLOWS 7장).
- 결과 컴포넌트를 복사해 새로 만들지 마라. 이유: 결과 페이지와 같은 컴포넌트를 써야 한다(ARCHITECTURE 패턴).
- 기존 테스트를 깨뜨리지 마라.
