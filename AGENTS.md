# 프로젝트: FinSight

카드·은행 거래내역 파일(CSV/엑셀)을 올리면 지출 구조·정기결제·절약 제안을 보여 주는 한국 개인 사용자용 SaaS.

## 문서
- `docs/PRD.md` 요구사항·분석 정확성 규칙·개인정보 / `docs/USER_FLOWS.md` 사용자 상태·시나리오 ID·에러 코드 / `docs/ARCHITECTURE.md` 구조·타입·DB·흐름·비용 / `docs/ADR.md` 기술 결정 / `docs/UI_GUIDE.md` 화면 / `docs/LANDING.md` 랜딩 문구 / `docs/ROADMAP.md` phase·step과 사람이 할 일.
- 문서와 다르게 구현해야 할 이유가 생기면 임의로 바꾸지 말고 step을 `blocked`로 멈추고 사유를 적는다.

## 기술 스택
- Next.js (App Router) + TypeScript strict mode
- Tailwind CSS, next-themes, Recharts, lucide-react
- SheetJS (공식 CDN tarball, 버전 고정. npm `xlsx` 금지)
- Supabase (Postgres + Auth: Google), `@supabase/ssr`, Supabase CLI(로컬 DB 테스트)
- Claude API (`@anthropic-ai/sdk`, 초기 모델 `claude-opus-5-6`), zod(구조화 출력)
- Polar (`@polar-sh/sdk`, Merchant of Record)
- Vitest, Vercel(`@vercel/analytics`, `@vercel/functions`), GitHub Actions + Vercel CLI 배포

## 아키텍처 규칙
- CRITICAL: 비밀키(Anthropic, Polar, Supabase service role)를 쓰는 코드는 서버에서만 실행한다(`src/services/`는 `import "server-only"`, `src/app/api/`, 서버 컴포넌트). 클라이언트 컴포넌트에서 `src/services/`를 import 하지 말고, 비밀값에 `NEXT_PUBLIC_`을 붙이지 말 것.
- CRITICAL: `npm run build`는 환경변수 없이 성공해야 한다. 환경변수는 `src/services/env.ts`로 요청 처리 시점에만 읽고, 없으면 `SERVICE_UNAVAILABLE`로 응답한다(`proxy.ts`는 통과시킨다). 모듈 최상위에서 읽거나 throw 하지 말 것.
- CRITICAL: 업로드 원본 파일과 개별 거래 행은 DB·스토리지·로그·오류 메시지·테스트 스냅샷·step 출력 어디에도 남기지 않는다. 로그에는 에러 코드·건수·요청 ID만 쓴다.
- CRITICAL: Claude에는 3가지만 보낸다. (1) 컬럼 추론: 정제한 헤더 + 값을 형태로 치환한 샘플 최대 5행 + 열 통계 (2) 분류: 정제한 고유 가맹점명. 송금·이체·개인 이름 의심 값은 보내지 않고 기타 (3) 요약: 코드가 계산한 집계값. 업로드 값은 JSON 데이터로 감싸고 지시로 쓰지 않는다. 규칙 상세는 `docs/ARCHITECTURE.md` §6.
- CRITICAL: 화면의 모든 숫자는 `src/lib/`가 계산한다. Claude 출력의 숫자를 표시하지 말고, 요약·제안에서 숫자가 든 문장은 버린다.
- CRITICAL: 모든 테이블에 RLS를 켠다. 사용자는 본인 행 조회와 본인 결과 삭제만 한다. 결과·사용량·비용·구독 쓰기는 `supabase/migrations/`의 RPC를 service role로 호출해서만 하며, 함께 바뀌어야 하는 변경은 RPC 하나(트랜잭션 하나)로 묶는다.
- CRITICAL: Claude 호출은 `running` 상태의 분석 시도 안에서만 한다. 호출마다 입력 크기·max_tokens·타임아웃·재시도 상한을 지정하고, 끝나는 즉시(실패·refusal 포함) 사용량을 기록한다. 결과 저장·무료 차감은 `complete_analysis` 하나로 처리한 뒤 응답한다.
- CRITICAL: 행 수를 잘라서 읽지 말 것(SheetJS `sheetRows` 등 금지). 한도를 넘으면 오류로 끝낸다.
- CRITICAL: Polar 웹훅은 서명 검증을 통과한 요청만 처리하고, `coalesce(modified_at, created_at)`이 저장값보다 같거나 새로운 상태만 반영한다(중복 이벤트는 같은 값을 다시 쓰므로 멱등).
- 에러 코드·문구는 `src/lib/errors.ts`(USER_FLOWS §6)만 쓴다. 파일 위치는 `docs/ARCHITECTURE.md` §1을 따른다. 순수 로직은 `src/lib/`, 외부 API·DB는 `src/services/`, 타입은 `src/types/`.

## 개발 프로세스
- CRITICAL: 새 기능은 테스트를 먼저 작성하고 통과하는 구현을 작성한다(TDD). 테스트는 대상 파일 옆 `*.test.ts(x)`에 둔다.
- 단위 테스트에서 Claude·Polar·Supabase를 실제로 호출하지 말고 모킹한다. RLS·RPC·동시성은 `tests/db/`에서 로컬 Supabase로 검증한다(`npm run test:db`, `npm run test`와 분리).
- 테스트 데이터는 `tests/fixtures/`의 합성 파일만 쓴다(실제 개인 거래내역 금지). 테스트 이름에 시나리오 ID(예: `S2.23`)를 넣는다.
- 커밋 메시지는 conventional commits 형식을 따른다(feat:, fix:, docs:, refactor:, test:, chore:).
- CRITICAL: 아래 규칙은 `.codex/hooks.json`의 훅이 확인한다. 훅이 놓치는 경우(셸로 파일을 쓰는 경우 등)에도 직접 지킨다.
  - 구현 파일을 만들거나 고치기 전에 테스트 파일이 있는지 확인하고, 없으면 테스트부터 작성한다.
  - 폴더 재귀 강제 삭제, git 강제 push, git hard reset, DB 테이블 삭제 명령을 실행하지 않는다.
  - `package.json`이 있으면 작업을 끝내기 전에 `npm run lint`, `npm run build`, `npm run test`를 모두 통과시킨다.

## 명령어
npm run dev      # 개발 서버
npm run build    # 프로덕션 빌드(환경변수 없이 성공해야 함)
npm run lint     # ESLint
npm run test     # 단위 테스트(외부 서비스 모킹)
npm run test:db  # 로컬 Supabase DB 테스트(Phase 1 auth step에서 추가, Docker 필요)
