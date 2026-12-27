# Step 1: polar-webhook

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§4 subscriptions·webhook_events·apply_subscription_state, §8)
- /docs/USER_FLOWS.md (S5.2, S5.3, S5.7~S5.15)
- /docs/ADR.md (ADR-010)
- src/services/polar.ts, src/lib/plan/subscription.ts, supabase/migrations/, tests/db/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

이벤트 이름·구독 필드·서명 검증 함수는 Polar 공식 문서로 확인한다.

1. **이벤트 변환** `src/lib/plan/polar-subscription.ts`(TDD): Polar 구독 객체 → RPC 입력. external customer id가 없거나 UUID가 아니면 null. 시각은 `modified_at`, 없으면 `created_at`.
2. **마이그레이션**: `apply_subscription_state` RPC(ARCHITECTURE §4). 순서 비교, event id 멱등, 구독 upsert, 체크아웃 상태 갱신을 트랜잭션 하나로 처리한다.
3. **`POST /api/webhooks/polar`**: 원문 body로 서명 검증 → 실패 403(S5.14) → 구독 이벤트만 RPC로 반영하고 커밋 후 2xx. 관련 없는 이벤트는 2xx로 무시, DB 실패는 5xx(S5.15).
4. **`POST /api/subscription/sync`**: 로그인 사용자의 고객 상태를 Polar에서 조회해 같은 RPC에 event id 없이 반영한다(S5.3). 60초에 여러 번 눌러도 문제없게 멱등으로 둔다.
5. **DB 테스트**: 중복·역순 이벤트(S5.13), 같은 시각의 이벤트, 갱신 시 새 주기 예산(S5.8), 해지(S5.9, S5.10), 환불 취소(S5.11), 재구독 뒤에 온 이전 구독 이벤트(S5.12), 처리 실패 후 같은 event id 재전송이 반영됨.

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
3. 결과에 따라 `phases/2-billing/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 서명 검증 전에 body를 파싱해 쓰지 마라. 이유: 위조 요청을 처리하게 된다(CLAUDE.md CRITICAL).
- 웹훅 본문을 로그나 DB에 통째로 남기지 마라. 이유: 이메일 등 개인정보가 들어 있다.
- 화면을 바꾸지 마라. 이유: 다음 step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
