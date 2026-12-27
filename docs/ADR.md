# Architecture Decision Records

## 철학
- 사용자의 금융 데이터는 최소한만 보고, 최소한만 보내고, 결과만 남긴다.
- 숫자는 코드가, 말은 Claude가 만든다. 화면의 숫자는 테스트로 증명할 수 있어야 한다.
- 비용과 권한은 DB 트랜잭션으로 지킨다. 애플리케이션 코드의 순서에 기대지 않는다.
- MVP는 작동하는 최소 구성. 큐·관리자 화면·외부 모니터링 같은 운영 인프라는 필요가 증명된 뒤에 붙인다.

---

### ADR-001: Next.js App Router + Vercel, GitHub Actions 배포
**결정**: Next.js(App Router, TypeScript strict)를 Vercel에 배포한다. 배포는 GitHub Actions + Vercel CLI이며 외부 서비스가 mock인 Phase 0부터 배포하되 출시 전까지 noindex로 검색 노출을 막는다. 유료 출시 전 Vercel Pro로 전환한다.
**대안**: Vercel Git 연동 자동 배포, 다른 호스팅.
**이유**: 서버 컴포넌트·API 라우트·스트리밍 응답을 한 프로젝트에서 처리한다. CLI 배포는 배포 조건(시크릿·package.json 존재)을 워크플로에서 통제한다.
**트레이드오프**: 함수 실행 시간(300초)과 요청 본문(4.5MB)에 묶인다. Hobby는 이용약관상 비상업 용도만 허용되고 Web Analytics 커스텀 이벤트도 Pro 이상이라 출시 시 고정비가 생긴다.
**검증**: Phase 0에서 API 키 없이 build 성공과 첫 배포, 4MiB 파일 업로드를 확인한다.

### ADR-002: Supabase (Postgres + Auth), 쓰기는 RPC로만
**결정**: Google 로그인은 Supabase Auth. 모든 테이블에 RLS를 켜고 사용자는 본인 행 조회(결과는 삭제 포함)만 한다. 결과·사용량·비용·구독 쓰기는 `security definer` RPC를 service role로만 호출한다.
**대안**: 앱 코드에서 여러 쿼리를 순서대로 실행, 별도 ORM과 DB.
**이유**: Supabase JS 클라이언트는 여러 문장의 트랜잭션을 지원하지 않는다. 예약·차감·정산·웹훅 반영처럼 함께 성공하거나 함께 실패해야 하는 변경을 plpgsql 함수 하나로 원자화한다.
**트레이드오프**: 핵심 로직 일부가 SQL에 있어 단위 테스트가 아니라 로컬 DB 테스트(`npm run test:db`)로 검증해야 한다.
**검증**: 다른 사용자 행 접근 거부, 동시 예약 중 하나만 성공, 트랜잭션 중간 실패 시 전체 롤백을 `tests/db/`에서 확인한다.

### ADR-003: Claude API `claude-opus-5-6`, 구조화 출력
**결정**: 컬럼 추론·가맹점 분류·요약 3종에 Claude를 쓰고 `output_config.format`(zod)으로 응답 형식을 강제한다. 초기 모델은 Opus 5.6($4/$20 per MTok).
**대안**: 규칙 기반 매핑·사전 분류만 사용, Opus 4.8($5/$25, 레거시), Opus 5.5(같은 단가, 30일 보존 필수 아님), 더 싼 모델(Sonnet 5.6 $2/$10, Haiku 5.5).
**이유**: 기관마다 다른 헤더·가맹점명을 규칙만으로 다루기 어렵다. 구조화 출력으로 파싱 실패를 줄인다.
**트레이드오프**: 호출 비용과 지연이 크다. adaptive thinking을 끌 수 없어 생각 토큰도 출력으로 과금된다. Opus 5.6은 입력·출력의 30일 보존이 필수라 개인정보처리방침에 적어야 한다.
**검증**: Phase 1에서 합성 파일로 호출별 비용·시간·분류 품질을 실측하고, 단순한 호출(분류)은 더 싼 모델과 비교해 호출별 모델·effort·상한을 확정한다.

### ADR-004: 원본 비저장, 메모리 처리
**결정**: 원본 파일과 개별 거래는 요청 처리 중 메모리에서만 쓰고 버린다. 저장하는 것은 집계 결과·요약·정기결제 가맹점명·생성한 표시용 이름이다.
**대안**: 원본을 스토리지에 두고 재분석 허용.
**이유**: 금융 데이터 유출 위험과 개인정보 처리 범위를 최소화하고, 이를 랜딩에서 약속할 수 있다.
**트레이드오프**: 재분석·카테고리 수정이 불가능하다(MVP 제외 범위). 지난 분석 비교는 저장된 집계값으로만 하므로 거래 단위 비교는 할 수 없다(ADR-014).
**검증**: 로그·에러·DB·테스트 스냅샷에 셀 값이 남지 않는지 테스트하고, 출시 전 데이터 흐름을 점검한다.

### ADR-005: 파싱은 코드, 의미 판단의 최종 책임도 코드
**결정**: 파일 읽기·헤더 탐지·행 수 검증은 코드가 한다. Claude는 열 구성만 추론하고, 상태·거래구분 값의 의미는 코드의 사전으로 판단한다. SheetJS 공식 CDN tarball을 버전 고정해 쓴다.
**대안**: 파일 일부를 Claude에 보내 파싱, npm `xlsx` 패키지.
**이유**: 원본 값을 보내지 않으면서 결과를 결정적으로 만든다. npm 레지스트리의 `xlsx`는 갱신이 멈춰 있다.
**트레이드오프**: 사전에 없는 값은 `AMBIGUOUS_FILE`로 실패하므로 기관별 사전 보강이 필요하다.
**검증**: 개인정보를 제거한 실제 기관 파일 구조와 합성 fixture로 매핑·부호·취소 해석을 테스트한다.

### ADR-006: 숫자는 코드, 말은 Claude
**결정**: 합계·비율·추이 등 모든 수치는 `src/lib/`가 계산한다. Claude 요약·제안은 숫자 없는 문장만 받고, 숫자가 든 문장은 버린다.
**대안**: Claude가 만든 수치를 그대로 표시, 숫자 자리표시자 치환.
**이유**: 금융 숫자의 오류는 신뢰를 잃게 한다. 숫자 금지는 검증이 가장 단순하다.
**트레이드오프**: 제안 문장이 덜 구체적이다. 구체적 수치는 옆의 차트·타일이 보여 준다.
**검증**: 집계 불변식 테스트와 숫자 문장 제거 테스트.

### ADR-007: 한 요청 안의 NDJSON 스트리밍
**결정**: `POST /api/analyses` 하나가 사전 검사 후 진행 단계를 NDJSON으로 흘려보내고 결과를 저장한다. 처리 promise는 `waitUntil`로 연결 종료와 분리한다.
**대안**: 백그라운드 작업 큐(별도 워커)와 폴링.
**이유**: 인프라를 늘리지 않고 진행 상황을 보여 준다. 분석은 270초 안에 끝나도록 상한을 둔다.
**트레이드오프**: 함수 최대 실행 시간에 묶이고, 중간 종료는 예약 만료(lease)로 복구한다.
**검증**: Phase 1에서 1,000건 파일 처리 시간 실측, 이탈·타임아웃 시나리오(S2.22, S2.26) 테스트.

### ADR-008: 요청 ID 멱등성과 사용자별 동시 분석 1건
**결정**: 클라이언트가 업로드마다 UUID 요청 ID를 만들고, 서버는 `analysis_attempts`의 기본키로 쓴다. `reserved` 상태는 사용자당 하나(부분 unique 인덱스 + advisory lock).
**대안**: 파일 해시로 중복 판단.
**이유**: 네트워크 재시도는 같은 결과를 받고, 사용자가 의도한 새 분석은 새 ID로 구분된다.
**트레이드오프**: 같은 파일의 새 분석은 다시 차감된다(안내로 대응).
**검증**: S2.23, S2.24 동시성·재시도 테스트.

### ADR-009: 요금 — 평생 무료 3회 + 월 9,900원, 비용 예약
**결정**: 계정당 평생 무료 3회(성공만 차감), 구독은 결제 주기마다 Claude 비용 5,000원 한도(1달러 = 1,500원 고정). 분석 전 최대 비용을 예약하고 장부 합으로 정산한다. 비용은 µUSD 정수.
**대안**: 월 횟수 제한, 사후 비용 집계만 사용.
**이유**: 횟수가 아니라 비용으로 묶어야 파일 크기와 관계없이 손실 상한이 생긴다. 예약은 마지막 분석까지 한도를 지킨다.
**트레이드오프**: 예약액이 커서 남은 한도를 다 쓰지 못할 수 있다. 고정 환율과 실제 비용이 어긋날 수 있다.
**검증**: Phase 1 실측으로 예약 상한을 조정하고, Phase 2에서 수수료·부가세를 반영해 경제성을 다시 계산한다.

### ADR-010: Polar (Merchant of Record)
**결정**: 결제·해지·결제수단 변경은 Polar 체크아웃과 고객 포털. 사용자 연결은 external customer id = Supabase 사용자 ID. 웹훅은 서명 검증, event id 멱등, `modified_at`(없으면 `created_at`) 순서 비교.
**대안**: 국내 PG 직접 연동.
**이유**: 사업자·세금 처리 부담 없이 구독 결제를 시작한다.
**트레이드오프**: 수수료(Starter 5% + $0.50, 미국 외 카드 +1.5%), 정산 잔액은 USD. 이용 정책이 재무 조언·자산관리 서비스를 금지해 심사에서 거절될 수 있다. 문서상 원화 가격과 한국 카드·카카오페이·네이버페이 구독 결제는 지원한다.
**검증**: Phase 2 시작 전에 서비스 허용 여부를 Polar에 문의해 답을 받는다(`docs/ops/polar-inquiry.md`). Phase 2에서 샌드박스로 신규·실패·갱신·해지·재구독·중복·역순 웹훅을 확인하고 원화 결제와 실제 청구액을 확인한다.

### ADR-011: 테스트 전략
**결정**: Vitest 단위 테스트(외부 서비스 모킹, TDD, 대상 파일 옆 `*.test.ts`)와 로컬 Supabase DB 테스트(`npm run test:db`)를 나눈다. 테스트 데이터는 `tests/fixtures/`의 합성 파일만 쓴다.
**대안**: 모든 테스트를 실제 DB로, E2E 중심.
**이유**: 하네스는 매 step `npm run test`로 완료를 판단하므로 Docker 없이 빨라야 한다. RLS·트랜잭션은 실제 Postgres로만 증명된다.
**트레이드오프**: DB 테스트는 Docker와 Supabase CLI가 있어야 돈다.
**검증**: 시나리오 ID를 테스트 이름에 넣고, 실패·경계값·권한 침범·중복 요청을 포함한다.

### ADR-012: 테마와 차트
**결정**: next-themes(`class`, 기본 system)와 CSS 변수, Recharts. 단일 데이터 색, 음수는 0 기준선 아래로.
**대안**: 다크 고정, 다색 팔레트.
**이유**: 무채색 바탕에 데이터만 색을 써서 숫자에 집중시킨다.
**트레이드오프**: 카테고리 구분을 색이 아니라 라벨·정렬로 해야 한다.
**검증**: 다크·라이트 대비 확인, 차트 내용을 표·텍스트로도 읽을 수 있는지 확인.

### ADR-013: Vercel Web Analytics + 서버 기록
**결정**: 방문과 로그인 CTA 클릭은 Vercel Web Analytics, 가입·분석·구독 지표는 DB 기록과 SQL(`docs/ops/metrics.sql`).
**대안**: 별도 분석 도구(GA 등).
**이유**: 쿠키 배너 없이 최소 측정. 핵심 전환은 서버 기록이 더 정확하다.
**트레이드오프**: 커스텀 이벤트는 Pro 이상. 방문자 식별이 일 단위라 장기 코호트는 서버 기록으로만 본다.
**검증**: Phase 4에서 이벤트 수집과 지표 쿼리를 배포 환경에서 확인한다.

### ADR-014: 구독 가치 — 지난 분석과 비교
**결정**: 구독자 전용 기능으로 지난 분석과의 비교를 둔다. 저장된 `AnalysisResult` 두 개를 코드가 비교하며 Claude를 쓰지 않는다. 비교 대상은 사용자가 고른다.
**대안**: AI 요약을 구독자 전용으로 전환, 여러 카드 파일 합산, 횟수만 차등.
**이유**: 매달 다시 올 이유가 되고(H8), 원본 비저장 원칙을 지키며 추가 비용이 없다. AI 요약을 잠그면 무료 사용자가 핵심 가치를 보지 못한다.
**트레이드오프**: 저장한 분석이 어느 카드의 것인지 모르므로 사용자가 다른 카드끼리 비교할 수 있다. 한 달짜리 파일끼리는 정기결제 변화를 일부만 보여 준다.
**검증**: 기간 길이 차이(3일·4일), 60일·28일 경계, 종류가 다른 분석, 잠긴 상태에서 데이터가 전달되지 않음을 테스트한다.

---

## 참고 문서
- [Vercel Functions 제한](https://vercel.com/docs/functions/limitations) (요청 본문·실행 시간)
- [Vercel 이용약관](https://vercel.com/legal/terms) (Hobby는 개인·비상업 용도만)
- [Vercel Web Analytics](https://vercel.com/docs/analytics), [커스텀 이벤트](https://vercel.com/docs/analytics/custom-events) (Pro·Enterprise 전용)
- [Claude Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/overview) (모델 ID·단가), [모델별 데이터 보존 요건](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention#model-specific-data-retention-requirements), [구조화 출력](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [Anthropic API 데이터 보존](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) (출시 전 재확인)
- [Polar 요금](https://polar.sh/resources/pricing), [Polar 수수료](https://polar.sh/docs/merchant-of-record/fees) (미국 외 카드 +1.5%, 세금 포함 결제액 기준), [결제수단](https://polar.sh/docs/features/checkout/payment-methods), [이용 정책](https://polar.sh/docs/merchant-of-record/acceptable-use), [세금 포함 가격](https://polar.sh/docs/features/tax-inclusive-pricing)
