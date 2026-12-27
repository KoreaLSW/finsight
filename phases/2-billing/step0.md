# Step 0: polar-checkout

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- docs/ops/polar-inquiry.md
- /docs/ARCHITECTURE.md (§4 checkout_sessions·open_checkout_session, §8 결제와 구독, §10)
- /docs/ADR.md (ADR-010)
- /docs/USER_FLOWS.md (S5.1, S5.4~S5.6, S5.12, S5.16)
- src/lib/plan/, src/services/env.ts, src/services/supabase/, supabase/migrations/, tests/db/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

**먼저 확인**: `docs/ops/polar-inquiry.md`의 `상태:`가 `승인`이 아니면 바로 `blocked`로 멈춘다. 사유에 "Polar의 서비스 허용 답변이 필요함"을 적는다. Docker가 없어도 `blocked`다.

SDK 사용법(체크아웃 생성, external customer id, 고객 세션, 샌드박스)은 `https://polar.sh/docs`에서 확인한다. 문서에 없는 이름을 추측하지 마라.

1. **마이그레이션**: `open_checkout_session` RPC(ARCHITECTURE §4). `tests/db/`에서 동시 호출이 열린 세션 하나로 모이는지, 만료 세션이 교체되는지, 사용자가 직접 호출할 수 없는지 확인한다.
2. **`src/services/polar.ts`**(TDD, SDK 모킹)
   ```ts
   export function createCheckout(input: { userId: string; email?: string }): Promise<{ id: string; url: string; expiresAt: string }>;
   export function createPortalUrl(userId: string): Promise<string>;
   ```
   external customer id는 Supabase 사용자 ID, success URL은 `APP_URL/dashboard?checkout=success`.
3. **`POST /api/checkout`**: 유효 구독(결제 실패 포함)이 있으면 `ALREADY_SUBSCRIBED`(S5.5) → 열린 체크아웃 재사용(S5.4) → 새로 만들어 RPC로 저장하고 **RPC가 돌려준 URL**로 응답한다(동시 요청이 같은 URL을 받게).
4. **`POST /api/portal`**: 구독 기록이 없으면 `NO_SUBSCRIPTION`(S5.16).
5. Polar 오류는 `PAYMENT_UNAVAILABLE`, 환경변수 누락은 `SERVICE_UNAVAILABLE`.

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

- 문의 상태를 직접 `승인`으로 바꾸지 마라. 이유: 사람이 답변을 받고 바꾼다.
- 이메일로 사용자와 고객을 연결하지 마라. 이유: 결제 이메일이 다를 수 있다. external customer id만 쓴다.
- 웹훅·구독 저장을 만들지 마라. 이유: 다음 step의 범위다.
- Polar 토큰이 없다고 `blocked`로 멈추지 마라. 이유: 모킹 테스트로 검증한다.
- 기존 테스트를 깨뜨리지 마라.
