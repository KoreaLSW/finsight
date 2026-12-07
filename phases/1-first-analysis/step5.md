# Step 5: auth

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/CLAUDE.md` (CRITICAL: 비밀키 서버 전용, RLS)
- `/docs/ARCHITECTURE.md` (디렉토리 구조의 auth 라우트, DB 표)
- `/docs/ADR.md` (ADR-002, ADR-010)
- `/docs/USER_FLOWS.md` (J1 S1.3~S1.11, S2.24, S4.2, S7.2)
- `src/components/ui/SiteHeader.tsx`, `src/lib/errors.ts`, `.env.example`

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. Supabase SSR 사용법은 Supabase 공식 문서(`@supabase/ssr`, Next.js App Router)를 확인하고 따른다.

## 작업

TDD 가드 때문에 `route.ts`, `middleware.ts`(또는 `proxy.ts`)도 같은 폴더에 테스트 파일이 먼저 있어야 편집할 수 있다.

1. `@supabase/supabase-js`, `@supabase/ssr`를 설치한다. `.env.example`에 `SUPABASE_URL=`, `SUPABASE_ANON_KEY=`, `SUPABASE_SERVICE_ROLE_KEY=`를 추가한다. `NEXT_PUBLIC_` 접두사를 쓰지 않는다(브라우저용 Supabase 클라이언트를 만들지 않는다, ADR-002).
2. **마이그레이션** `supabase/migrations/0001_init.sql`
   - ARCHITECTURE.md DB 표의 4개 테이블(`analyses`, `usage`, `subscriptions`, `usage_costs`). `user_id`는 `auth.users(id) on delete cascade`.
   - RLS 활성화 + 정책: `analyses`는 본인 행 select·insert·delete. `usage`, `subscriptions`, `usage_costs`는 본인 행 select만.
   - `auth.users` insert 트리거로 `usage` 행(free_analyses_used 0)을 만든다 (S1.9).
   - `increment_free_usage(p_user_id uuid) returns boolean`: `free_analyses_used < 3`일 때만 +1하고 성공 여부 반환(S2.22). `security definer`, `anon`·`authenticated`의 실행 권한을 회수해 service role만 호출하게 한다.
   - 인덱스: `analyses(user_id, created_at desc)`, `usage_costs(user_id, created_at)`.
3. **Supabase 클라이언트**
   - `src/services/supabase/server.ts`: 쿠키 기반 서버 클라이언트 생성 함수와 `getUser()`(로그인 사용자 또는 null).
   - `src/services/supabase/admin.ts`: service role 클라이언트(`import "server-only"`). 웹훅·사용량 차감·비용 기록에서만 쓴다.
   - 환경변수는 모듈 최상단이 아니라 함수 호출 시점에 읽는다(환경변수 없이도 `npm run build`가 통과해야 한다).
4. **순수 함수** (TDD)
   - `src/lib/auth/next-path.ts`: `safeNextPath(raw: string | null | undefined): string` — `/`로 시작하고 `//`·`/\`로 시작하지 않는 경로만 허용, 아니면 `/dashboard` (S1.6).
   - `src/lib/auth/guard.ts`: `guardRedirect(pathname: string, search: string, isLoggedIn: boolean): string | null` — `/dashboard` 하위를 비로그인으로 접근하면 `/login?next=<인코딩된 pathname+search>`, 그 외 null (S1.6, S4.2).
   - `src/lib/auth/in-app-browser.ts`: `detectInAppBrowser(userAgent: string): "kakaotalk" | "instagram" | "facebook" | "naver" | "line" | null`, `kakaoExternalUrl(url: string): string` (`kakaotalk://web/openExternal?url=` + 인코딩) (S1.3).
5. **라우트** (각각 `route.test.ts`, Supabase는 모킹)
   - `src/app/auth/login/route.ts` POST(form): `next`를 받아 Google `signInWithOAuth`(redirectTo = `<origin>/auth/callback?next=<인코딩>`) → 303으로 Google URL. 실패 → `/login?error=callback`.
   - `src/app/auth/callback/route.ts` GET: `error` 파라미터(access_denied 등) → `/login?error=cancelled` (S1.4). `code` 교환 성공 → `safeNextPath(next)`, 실패 → `/login?error=callback` (S1.5).
   - `src/app/auth/logout/route.ts` POST: 로그아웃 → `/` (S7.2).
6. **미들웨어**: 설치된 Next.js 버전의 규칙(`middleware.ts` 또는 `proxy.ts`)을 따른다. 세션 갱신 + `guardRedirect` 적용. `/api/*`는 리다이렉트하지 않는다(API는 스스로 401을 돌려준다).
7. **로그인 페이지** `src/app/login/page.tsx`
   - 로그인 상태면 `safeNextPath(next)`로 리다이렉트.
   - "Google로 계속하기" 버튼 = `/auth/login`으로 POST하는 form(hidden `next`).
   - `?error=cancelled` → "로그인이 취소됐어요. 다시 시도해 주세요", `?error=callback` → "로그인하지 못했어요. 다시 시도해 주세요".
   - 요청 user-agent가 인앱 브라우저면 Google 버튼 대신 "외부 브라우저에서 열어 주세요" 안내 + 주소 복사 버튼(client 컴포넌트) + 카카오톡이면 외부 브라우저 열기 링크 (S1.3).
   - 하단: "로그인하면 이용약관과 개인정보처리방침에 동의하게 돼요" + `/terms`, `/privacy` 링크 (S1.11). 두 페이지는 Phase 3에서 만든다.
8. **헤더**: 비로그인 → "로그인"(`/login`), 로그인 → "대시보드"(`/dashboard`) + "로그아웃"(`/auth/logout` POST form) (S1.7).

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
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"` (실제 Google 로그인은 Supabase 프로젝트 설정 후 확인해야 한다는 점을 summary에 적는다)
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 브라우저용 Supabase 클라이언트를 만들지 마라. 이유: ADR-002, 모든 Supabase 접근은 서버에서.
- 실제 Supabase 프로젝트에 연결하거나 마이그레이션을 원격에 적용하지 마라. 이유: 사용자 계정이 필요하다. 적용 방법은 Phase 4 배포 문서에서 안내한다. 키가 없다는 이유로 blocked 처리하지 마라.
- `/dashboard`, `/terms`, `/privacy` 페이지를 만들지 마라. 이유: 이후 step의 범위다.
- 기존 테스트를 깨뜨리지 마라.
