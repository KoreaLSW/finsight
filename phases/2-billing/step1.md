# Step 1: polar-webhook

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/CLAUDE.md` (CRITICAL: 웹훅 서명 검증, 구독 테이블 쓰기는 service role)
- `/docs/ADR.md` (ADR-004, ADR-010)
- `/docs/USER_FLOWS.md` (3장 사용자 상태, J5 S5.8~S5.10·S5.14, J6 S6.2~S6.5)
- `/docs/ARCHITECTURE.md` (DB 표의 `subscriptions`)
- `src/services/polar.ts`, `src/services/supabase/admin.ts`, `supabase/migrations/0001_init.sql`, `src/lib/plan/state.ts`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 웹훅 서명 검증과 이벤트 이름·구독 객체 필드는 Polar 공식 문서에서 확인하고 추측하지 마라.

## 작업

TDD 가드 때문에 `route.ts`도 같은 폴더에 `route.test.ts`가 먼저 있어야 편집할 수 있다.

1. **이벤트 변환** `src/lib/billing/subscription-event.ts` (TDD):
   ```ts
   export interface SubscriptionUpsert {
     userId: string; polarCustomerId: string; polarSubscriptionId: string; status: string;
     currentPeriodStart: string | null; currentPeriodEnd: string | null; cancelAtPeriodEnd: boolean; updatedAt: string;
   }
   export function toSubscriptionUpsert(event: unknown): SubscriptionUpsert | null;
   ```
   - 구독 관련 이벤트만 변환하고 나머지는 null. `userId`는 고객의 외부 ID. 외부 ID가 없으면 null(S5.10).
   - `updatedAt`은 구독 객체의 수정 시각(없으면 생성 시각).
2. **마이그레이션** `supabase/migrations/0002_upsert_subscription.sql`: `upsert_subscription(...)` 함수 — `user_id` 기준 upsert하되 저장된 `updated_at`이 새 값보다 같거나 새로우면 덮어쓰지 않는다(S5.8). `security definer`, service role만 실행.
3. **`POST /api/webhooks/polar`**
   - Polar 문서의 방법으로 서명을 검증한다. 실패 → 403, DB 변경 없음 (S5.9).
   - `toSubscriptionUpsert` 결과가 있으면 admin 클라이언트로 `upsert_subscription` 호출. 없으면 무시.
   - 처리한 이벤트·무시한 이벤트 모두 2xx로 빨리 응답한다. 로그에는 이벤트 종류와 결과만 남긴다.
4. **테스트**: 서명 실패 403(S5.9), 생성·활성화 → active(S5.3 이후 반영), 기간 말 해지 예약 → cancelAtPeriodEnd true(S6.2), 해지·회수 → status 반영(S6.3), past_due(S6.4), 재구독 덮어쓰기(S6.5), 갱신으로 currentPeriodStart가 바뀜(S5.14), 오래된 이벤트 무시(S5.8 — RPC 호출 인자와 SQL 조건으로 확인), 외부 ID 없음 무시(S5.10).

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
3. 결과에 따라 `phases/2-billing/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 서명 검증 전에 본문을 신뢰해 DB를 바꾸지 마라. 이유: CLAUDE.md CRITICAL.
- 사용자 세션 클라이언트로 `subscriptions`를 쓰지 마라. 이유: 쓰기는 service role만(RLS는 select만 허용).
- 대시보드 UI를 바꾸지 마라. 이유: 다음 step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
