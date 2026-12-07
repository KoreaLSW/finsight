# 프로젝트: FinSight

카드·은행 거래내역 파일(CSV/엑셀)을 올리면 Claude가 분석해 지출 대시보드를 보여주는 한국 개인 사용자용 SaaS. 상세는 `docs/PRD.md`.

## 기술 스택
- Next.js (App Router) + TypeScript strict mode
- Tailwind CSS, next-themes (다크/라이트 전환), Recharts (차트)
- Supabase (Postgres + Auth: Google 로그인), `@supabase/ssr`
- Claude API (`@anthropic-ai/sdk`, 모델 `claude-opus-5-5`)
- Polar (결제, Merchant of Record)
- Vitest (테스트), Vercel (배포), Vercel Web Analytics (페이지 방문 측정)

## 아키텍처 규칙
- CRITICAL: 비밀키(Anthropic, Polar, Supabase service role)를 쓰는 코드는 서버에서만 실행한다(`src/services/`, `src/app/api/`, 서버 컴포넌트). 클라이언트 컴포넌트에서 import 하지 말고, 비밀값에 `NEXT_PUBLIC_` 접두사를 붙이지 말 것.
- CRITICAL: 업로드 원본 파일과 개별 거래 행은 DB·스토리지·로그 어디에도 저장하지 않는다. DB에는 분석 결과(집계·인사이트)만 저장한다.
- CRITICAL: Claude에는 필요한 최소 데이터만 보낸다. 컬럼 추론은 헤더 + 숫자를 가린 샘플 5행, 분류는 중복 제거한 가맹점명, 인사이트는 코드가 계산한 집계값만. 거래 행 전체나 카드번호를 보내지 말 것.
- CRITICAL: 금액 합계·비율·추이 등 화면에 나오는 모든 숫자는 코드(`src/lib/`)가 계산한다. Claude가 만든 숫자를 그대로 표시하지 말 것.
- CRITICAL: 사용자 데이터 테이블은 Supabase RLS로 본인 행만 읽을 수 있어야 한다. 사용량·구독 테이블 쓰기는 서버의 service role로만 한다. Polar 웹훅은 서명 검증을 통과한 요청만 처리한다.
- 파일 위치는 `docs/ARCHITECTURE.md`를 따른다. 순수 로직은 `src/lib/`, 외부 API 래퍼는 `src/services/`, 타입은 `src/types/`.

## 개발 프로세스
- CRITICAL: 새 기능 구현 시 반드시 테스트를 먼저 작성하고, 테스트가 통과하는 구현을 작성할 것 (TDD)
- 테스트에서 Claude·Polar·Supabase를 실제로 호출하지 말 것. 모킹한다. 테스트 데이터는 `tests/fixtures/`의 합성 파일만 쓴다(실제 개인 거래내역 금지).
- 커밋 메시지는 conventional commits 형식을 따를 것 (feat:, fix:, docs:, refactor:)

## 명령어
npm run dev      # 개발 서버
npm run build    # 프로덕션 빌드
npm run lint     # ESLint
npm run test     # 테스트
