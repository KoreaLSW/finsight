# Step 0: deploy-prep

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/docs/ADR.md` (ADR-001, ADR-002, ADR-004, ADR-011)
- `/docs/PRD.md` (확인 필요 항목)
- `/docs/USER_FLOWS.md` (S1.3, 7장)
- `.env.example`, `supabase/migrations/`, `src/app/layout.tsx`, `src/app/api/analyses/route.ts`(`maxDuration`)

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

1. `@vercel/analytics`를 설치하고 루트 레이아웃에 `<Analytics />`를 한 번 넣는다 (ADR-011).
2. `.env.example`의 모든 변수에 한 줄 설명 주석을 단다. 코드에서 읽는 환경변수가 모두 들어 있는지 확인한다.
3. 환경변수 없이도 `npm run build`가 통과하는지 확인한다(모듈 최상단에서 환경변수를 읽는 곳이 있으면 호출 시점으로 옮긴다).
4. **배포 체크리스트** `docs/ops/deploy.md` (하위 폴더라 step 프롬프트에 자동으로 들어가지 않는다). 사람이 순서대로 따라 할 수 있게 쓴다:
   - Supabase: 프로젝트 생성(리전 선택), `supabase/migrations/` 적용 방법(Supabase CLI), Auth → Google 공급자 설정, Site URL과 Redirect URL(로컬·운영의 `/auth/callback`).
   - Google Cloud: OAuth 동의 화면(개인정보처리방침 URL 필요), OAuth 클라이언트, 승인된 리디렉션 URI(Supabase 콜백 주소).
   - Anthropic: API 키 발급.
   - Polar: 샌드박스 조직 → 상품(월 9,900원, 원화 불가 시 USD 환산가) → 웹훅 엔드포인트 `<도메인>/api/webhooks/polar`와 구독 이벤트 선택 → 비밀값. 출시 때 `POLAR_SERVER=production`으로 바꾸고 운영 조직에서 같은 작업 반복.
   - Vercel: 프로젝트 가져오기, 환경변수, 함수 최대 실행 시간이 `maxDuration`과 맞는 플랜인지 확인, Web Analytics 켜기, 도메인 연결.
   - 출시 전 확인: `CONTACT_EMAIL` 교체, 약관·처리방침 법률 검토와 시행일·국가 자리표시 채우기, Polar 원화·국내 카드 지원 확인 후 랜딩·구독 카드 안내 문구 결정, 카카오톡 인앱 브라우저 외부 열기 동작 확인(S1.3).
   - 각 공식 문서 링크를 단다. 화면 메뉴 이름은 공식 문서에서 확인한 것만 쓴다.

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

- 실제 배포, 외부 서비스 설정, 키 발급을 시도하지 마라. 이유: 사용자 계정이 필요하다. 이 step은 코드와 체크리스트만 준비한다. 그 이유로 blocked 처리하지도 마라.
- 비밀값을 커밋하지 마라(`.env.local` 등). 이유: 보안.
- `docs/` 최상위에 새 `.md`를 만들지 마라. 이유: 최상위 문서는 모든 step 프롬프트에 들어간다. `docs/ops/`에 둔다.
- 기존 테스트를 깨뜨리지 마라.
