# Step 2: plan-ui

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/USER_FLOWS.md (§3, J5)
- /docs/UI_GUIDE.md (버튼, 상태 배너)
- /docs/ARCHITECTURE.md (§8 재확인, §11)
- src/components/dashboard/, src/app/dashboard/, src/lib/plan/, src/app/api/checkout/route.ts, src/app/api/portal/route.ts, src/app/api/subscription/sync/route.ts

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **버튼** `src/components/dashboard/`(client): `SubscribeButton`(`/api/checkout` → 같은 탭 이동, 진행 중 비활성화, `ALREADY_SUBSCRIBED`면 새로고침), `ManageSubscriptionButton`(`/api/portal`).
2. **상태별 배치**: USER_FLOWS §3 표대로 배너와 업로드 불가 자리에 버튼을 넣는다. 구독 카드 문구: "월 9,900원"(상수에서), "이용 한도 안에서 횟수 제한 없이 분석", "지난 분석과 비교", "언제든 해지".
3. **결제 확인**(S5.2, S5.3): `?checkout=success`로 돌아오면 서버에서 한 번 재확인하고, 반영되지 않았으면 "결제 확인 중"과 3초 간격 `router.refresh()`(최대 30초), 이후 "다시 확인" 버튼(`/api/subscription/sync`). 대기·완료·시간 초과 판정은 순수 함수로 만든다(TDD, `src/lib/plan/checkout-status.ts`).
4. 무료 횟수를 다 쓴 사용자의 결과 페이지에 구독 안내를 넣는다.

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

- 비용의 원화 금액이나 사용 비율을 보여 주지 마라. 이유: 80% 경고와 한도 도달만 알린다(USER_FLOWS §3).
- `?checkout=success`만 보고 구독 중으로 표시하지 마라. 이유: 주소는 누구나 입력할 수 있다. DB 상태로만 판단한다.
- 결과 비교를 만들지 마라. 이유: 다음 step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
