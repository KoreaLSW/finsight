# Step 1: scenario-qa

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/USER_FLOWS.md (전체)
- /docs/ARCHITECTURE.md (§4, §9)
- /docs/PRD.md (비용 제한, 감수한 위험)
- docs/ops/deploy.md, supabase/migrations/, tests/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **QA 체크리스트** `docs/ops/qa-checklist.md`: 모든 시나리오 ID를 한 줄씩 `- [ ] S2.8 암호 걸린 엑셀 — 준비물, 확인 방법`으로 적고, 자동 테스트가 있는 항목은 테스트 파일을 함께 적는다. 360px·다크·키보드 점검, 실제 기관 파일 점검표(기관명은 사람이 채움), 최대 크기·거래 수 파일, 비교 기능(같은 카드 두 달, 카드와 은행, 잠긴 상태)을 포함한다.
2. **누락 검사** `tests/docs/scenario-coverage.test.ts`: USER_FLOWS §4 표의 시나리오 ID가 체크리스트에 모두 있고, 체크리스트에 없는 ID가 섞여 있지 않은지 확인한다.
3. **지표 SQL** `docs/ops/metrics.sql`: H2·H4·H5·H6·H7·H8과 분석당 비용(평균·상위 5%·실패 비용), 예약액 대비 정산액, 주기별 한도 도달 구독자 비율. 감시 쿼리: 짧은 기간 다중 가입 추이, 반복 실패, 일일 비용. H1·H3은 Web Analytics에서 보는 방법을 주석으로 적는다.
4. **SQL 검증** `tests/db/`: 로컬 DB에 합성 행을 넣고 쿼리마다 오류 없이 실행되고 기대값이 나오는지 확인한다. Docker가 없으면 `blocked`.
5. 자동 테스트가 없는 시나리오 중 단위 테스트로 확인할 수 있는 것을 찾아 테스트를 더한다. 버그를 발견하면 고치되, 문서와 다르게 바꿔야 하면 `blocked`로 멈춘다.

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
3. 결과에 따라 `phases/4-launch/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 체크리스트 항목을 확인 완료로 표시하지 마라. 이유: 수동 QA는 사람이 배포 환경에서 한다.
- 지표 쿼리에서 이메일·가맹점명·결과 본문을 조회하지 마라. 이유: 집계값만 필요하다.
- 기존 테스트를 깨뜨리지 마라.
