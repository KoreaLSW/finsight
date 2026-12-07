# Step 0: polar-checkout

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ADR.md` (ADR-004)
- `/docs/ARCHITECTURE.md` (데이터 흐름 [결제]·[해지])
- `/docs/USER_FLOWS.md` (J5 S5.3, S5.7, S5.10, J6 S6.1, 6장 에러 코드)
- `src/lib/plan/`, `src/services/analyses.ts`(`getPlanContext`), `src/services/supabase/`, `src/lib/errors.ts`, `.env.example`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

TDD 가드 때문에 `route.ts`도 같은 폴더에 `route.test.ts`가 먼저 있어야 편집할 수 있다.

1. **Polar SDK 확인**: Polar 공식 문서(`https://polar.sh/docs`)에서 TypeScript SDK 패키지, 체크아웃 생성(외부 고객 ID 지정), 고객 포털 세션 생성, 샌드박스 서버 지정 방법을 확인한다. 문서에 없는 API 이름을 추측하지 마라. 문서를 확인할 수 없으면 `blocked`로 기록한다.
2. `.env.example`에 `POLAR_ACCESS_TOKEN=`, `POLAR_PRODUCT_ID=`, `POLAR_WEBHOOK_SECRET=`, `POLAR_SERVER=sandbox`(sandbox | production)를 추가한다. 환경변수는 함수 호출 시점에 읽는다.
3. **서비스** `src/services/polar.ts` (`import "server-only"`, TDD — SDK 모킹):
   ```ts
   export async function createCheckoutUrl(input: { userId: string; email: string | null; successUrl: string }): Promise<string>; // 외부 고객 ID = userId (S5.10)
   export async function createPortalUrl(input: { userId: string }): Promise<string>;
   ```
4. **`POST /api/checkout`**: 세션 없음 → 401. 사용자 상태가 active·cancel_scheduled·limit_reached·past_due면 409 ALREADY_SUBSCRIBED (S5.7; past_due는 구독 관리에서 결제 수단을 바꾼다). 그 외 → `createCheckoutUrl`(successUrl = `<origin>/dashboard?checkout=success`) → `200 { url }` (S5.3).
5. **`POST /api/portal`**: 세션 없음 → 401. `subscriptions` 행이 없으면 404 NO_SUBSCRIPTION. 있으면 `createPortalUrl` → `200 { url }` (S6.1).
6. Polar 호출 실패(네트워크, 인증, 응답 오류) → 503 PAYMENT_UNAVAILABLE. `src/lib/errors.ts`에 이 코드가 없으면 USER_FLOWS 6장 문구 그대로 추가하고 테스트도 추가한다.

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

- 테스트에서 실제 Polar API를 호출하지 마라. 이유: CLAUDE.md 개발 프로세스 규칙.
- Polar 토큰이 없다는 이유로 blocked 처리하지 마라. 이유: AC는 모킹된 테스트만 요구한다.
- 웹훅과 구독 상태 저장을 만들지 마라. 이유: 다음 step의 범위다.
- 이메일로 사용자와 Polar 고객을 연결하지 마라. 이유: 결제 이메일이 다를 수 있다(S5.10). 연결은 외부 고객 ID로만.
- 기존 테스트를 깨뜨리지 마라.
