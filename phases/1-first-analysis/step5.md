# Step 5: auth

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§4 데이터베이스, §7 요청 제한, §10 환경변수)
- /docs/ADR.md (ADR-002, ADR-008, ADR-009, ADR-011)
- /docs/USER_FLOWS.md (S1.5~S1.10, S2.23~S2.30, S6.1)
- src/lib/plan/, src/services/env.ts, src/components/ui/SiteHeader.tsx

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

**먼저 확인**: `docker info`와 Supabase CLI(`npx supabase --version`)가 동작하지 않으면 바로 `blocked`로 멈춘다. 사유에 "Docker Desktop 실행과 Supabase CLI가 필요함"을 적는다. RLS와 트랜잭션은 실제 Postgres로만 검증할 수 있다. Supabase SSR과 Next.js `proxy` 사용법은 공식 문서로 확인한다.

1. **마이그레이션** `supabase/migrations/`: ARCHITECTURE §4의 테이블·부분 unique 인덱스·외래 키·RLS 전부. `auth.users` 생성 트리거로 `user_quotas` 행을 만든다. RPC는 `record_rejected_attempt`, `reserve_analysis`, `record_claude_usage`, `complete_analysis`, `fail_analysis`, `expire_stale_attempts`, `get_my_usage`. `security definer` 함수는 `search_path`를 고정하고 `public`·`anon`·`authenticated`의 실행 권한을 회수한다(`get_my_usage`만 `authenticated` 허용).
2. **DB 테스트** `tests/db/`와 `npm run test:db`(별도 Vitest 설정): 다른 사용자 행 조회·삭제 거부, 사용자의 직접 insert·update와 RPC 호출 거부, 동시 예약 중 하나만 성공(S2.23), 같은 요청 ID(S2.24), 요청 제한(S2.27), 일일 상한 동시 도달(S2.28), 예산 부족(S2.30), 완료 중 실패 시 전체 롤백, lease 만료 정산, 결과 삭제 뒤에도 사용액 유지, 무료 횟수가 3을 넘지 않음, 탈퇴 시 연쇄 삭제와 기록 보존(S6.1).
3. **클라이언트** `src/services/supabase/server.ts`(쿠키 세션, `getUser`), `admin.ts`(service role).
4. **순수 함수** `src/lib/auth/`(TDD): `safeNextPath(raw)`(`/`로 시작하고 `//`·`/\`·제어 문자가 없는 내부 경로만, S1.10), `detectInAppBrowser(userAgent)`(S1.7). 필요하면 ARCHITECTURE §1에 폴더 한 줄을 더한다.
5. **라우트** `auth/login`(POST), `auth/callback`(GET), `auth/logout`(POST). redirect 주소는 요청 헤더가 아니라 `APP_URL`로 만든다.
6. **`src/proxy.ts`**: 세션 갱신, `/dashboard/*` 보호(S1.8). Supabase 환경변수가 없으면 통과시킨다. `/api/*`는 리다이렉트하지 않는다.
7. **로그인 페이지**: Google 버튼, 취소·실패 안내(S1.6), 로그인 상태면 이동(S1.9), 인앱 브라우저 안내(S1.7), 약관·처리방침 링크.
8. **헤더**: 비로그인 "로그인", 로그인 "대시보드"와 "로그아웃".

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
3. 결과에 따라 `phases/1-first-analysis/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 브라우저용 Supabase 클라이언트를 만들지 마라. 이유: 모든 접근은 서버에서 한다(ARCHITECTURE §1).
- 원격 Supabase에 연결하거나 마이그레이션을 적용하지 마라. 이유: 사람이 한다.
- 구독·체크아웃 RPC를 만들지 마라. 이유: Phase 2의 범위다. 테이블만 만든다.
- 기존 테스트를 깨뜨리지 마라.
