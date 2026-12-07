# Step 1: scenario-qa

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/USER_FLOWS.md` (전체 — 2장 가설과 4장 모든 시나리오)
- `/docs/ARCHITECTURE.md` (DB 표)
- `docs/ops/deploy.md`, `supabase/migrations/`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

1. **수동 QA 체크리스트** `docs/ops/qa-checklist.md`
   - USER_FLOWS 4장의 모든 시나리오 ID를 체크박스 한 줄씩: `- [ ] S2.6 암호 걸린 엑셀 — <준비물과 확인 방법>`. 준비물은 `tests/fixtures/`의 파일, Polar 샌드박스 결제, 휴대폰(카카오톡·인스타그램 인앱 브라우저) 등 구체적으로.
   - 실제 파일 점검(H4) 절: 실제 카드사·은행 파일을 몇 곳 받아 업로드하고, 성공·실패와 실패 코드를 기록하는 표(기관명은 사람이 채운다).
   - 공통 요구사항(USER_FLOWS 5장) 점검: 360px, 다크·라이트, 키보드 업로드, 시간대.
2. **시나리오 누락 검사 테스트** `tests/docs/qa-coverage.test.ts`: USER_FLOWS.md에서 `S<숫자>.<숫자>` 형식 ID를 모두 뽑아 `qa-checklist.md`에 하나도 빠짐없이 있는지 확인한다.
3. **가설 지표 쿼리** `docs/ops/metrics.sql` — USER_FLOWS 2장 가설별 SQL(Supabase SQL 편집기에서 실행):
   - H2: 가입자 중 분석 1회 이상인 비율.
   - H4: `usage_costs.outcome` 분포(성공률, 실패 코드별 건수).
   - H5: 분석 2회 이상 사용자 비율.
   - H6: 무료 소진 사용자 중 구독 전환 비율.
   - H8: 구독자별 결제 주기당 분석 수.
   - 비용: 분석 1회 평균 비용(USD, 원화 환산 1,500원 기준), 구독자 결제 주기당 평균 사용액.
   - H1·H3·H7은 Vercel Analytics와 Polar 대시보드에서 보는 방법을 주석으로 적는다.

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
3. 결과에 따라 `phases/4-launch/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 체크리스트 항목을 "확인함"으로 표시하지 마라. 이유: 수동 QA는 사람이 배포 환경에서 한다.
- 지표 쿼리에서 개인을 식별하는 값(이메일, 가맹점명)을 조회하지 마라. 이유: 지표는 집계값만 필요하다.
- 기존 테스트를 깨뜨리지 마라.
