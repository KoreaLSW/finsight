# 아키텍처

## 디렉토리 구조
```
src/
├── app/
│   ├── page.tsx                         # 랜딩
│   ├── terms/page.tsx, privacy/page.tsx # 이용약관, 개인정보처리방침
│   ├── demo/page.tsx                    # 샘플 결과 (합성 데이터, 로그인 불필요)
│   ├── guide/page.tsx                   # 내역 받는 법
│   ├── login/page.tsx                   # Google 로그인 버튼, 인앱 브라우저 안내, ?next= 처리
│   ├── auth/login/route.ts              # signInWithOAuth 후 Google로 리다이렉트
│   ├── auth/callback/route.ts           # OAuth 코드 교환 → /dashboard
│   ├── auth/logout/route.ts
│   ├── dashboard/page.tsx               # 업로드 + 사용량/구독 상태 + 지난 분석 목록
│   ├── dashboard/analyses/[id]/page.tsx # 분석 결과
│   └── api/
│       ├── analyses/route.ts            # POST: 사전 검사 → 진행 단계 NDJSON 스트림 → 저장
│       ├── analyses/[id]/route.ts       # DELETE
│       ├── checkout/route.ts            # Polar 체크아웃 URL 생성
│       ├── portal/route.ts              # Polar 고객 포털 URL 생성
│       └── webhooks/polar/route.ts      # 구독 상태 동기화
├── components/        # UI 컴포넌트 (landing/, dashboard/, charts/, ui/)
├── lib/               # 순수 로직: 디코딩·파싱, 헤더 탐지, 마스킹, 정규화, 집계, 정기결제 탐지, 이용 가능 판정
├── services/          # 외부 API 래퍼: claude.ts, polar.ts, supabase/server.ts, supabase/admin.ts
├── types/             # 공용 타입
└── middleware.ts      # 세션 갱신, /dashboard 보호 (Next.js 버전이 proxy.ts를 쓰면 그 이름으로)
supabase/migrations/   # 테이블·RLS SQL
tests/fixtures/        # 합성 CSV·엑셀
```
- 테스트는 대상 파일 옆에 `*.test.ts`로 둔다.
- `services/supabase/server.ts`: 사용자 세션 클라이언트(RLS 적용). `services/supabase/admin.ts`: service role 클라이언트. 웹훅과 사용량 차감에서만 쓴다.

## 핵심 타입 (`src/types/`)
```ts
type Category = "식비" | "카페·간식" | "쇼핑" | "교통" | "주거·통신" | "의료·건강" | "문화·여가" | "교육" | "기타";

interface Transaction { date: string /* YYYY-MM-DD */; merchant: string; amount: number /* 원, 지출 양수·취소 음수 */ }

// 열 번호는 0부터. 금액은 한 열(부호 또는 입출금 구분 열로 판별)이거나 출금·입금 두 열(은행 내역)
interface ColumnMapping {
  headerRowIndex: number;
  date: number;
  merchant: number;
  amount: { kind: "single"; column: number; directionColumn?: number } | { kind: "split"; outflow: number; inflow: number };
  status?: number; // 승인/취소 상태 열
}

interface AnalysisResult {
  schemaVersion: 1; // 구조를 바꾸면 올리고, 결과 페이지는 지난 버전도 렌더링한다
  period: { start: string; end: string };
  totals: { spending: number; transactionCount: number; excluded: { income: number; cancelled: number; unreadable: number } };
  categories: { category: Category; amount: number; ratio: number }[];
  trend: { granularity: "day" | "month"; points: { date: string; amount: number }[] };
  recurring: { merchant: string; monthlyAmount: number; occurrences: number; source: "pattern" | "ai" }[];
  insights: { summary: string; tips: string[] };
}
```

## DB (Supabase)
| 테이블 | 컬럼 | RLS |
|---|---|---|
| `analyses` | id uuid, user_id, created_at, file_name, transaction_count, result jsonb(`AnalysisResult`) | 본인 행 select·insert·delete |
| `usage` | user_id PK, free_analyses_used int default 0 | 본인 행 select만. 쓰기는 service role |
| `subscriptions` | user_id PK, polar_customer_id, polar_subscription_id, status, current_period_start, current_period_end, cancel_at_period_end, updated_at | 본인 행 select만. 쓰기는 service role(웹훅) |
| `usage_costs` | id, user_id, created_at, cost_usd numeric, outcome text(`success` 또는 에러 코드) | 본인 행 select만. 쓰기는 service role. 분석을 삭제해도 남는다 |

- 비용 = 입력 토큰 × $4/1M + 출력 토큰 × $20/1M (단가는 `src/services/claude.ts`의 모델 상수 옆). 이용 한도 판정 = `current_period_start` 이후 `usage_costs.cost_usd` 합계 × 1,500원 ≥ 5,000원. 상수(무료 3회, 한도 5,000원, 환율 1,500, 경고 비율 0.8)는 `src/lib/plan/`에 둔다.

- 사용자 상태(무료/무료 소진/구독 중/해지 예약/결제 실패/해지됨)와 이용 가능 판정은 `docs/USER_FLOWS.md` 3장 표를 따른다. 판정 함수는 `src/lib/`의 순수 함수 하나로 둔다.

## 데이터 흐름
```
[분석] UploadForm(Client) --multipart--> POST /api/analyses
  ─ 사전 검사: 실패하면 일반 JSON 에러 응답 ─
  1. 세션 확인 (401)
  2. 이용 가능 판정 (402 FREE_EXHAUSTED·PAYMENT_FAILED / 429 LIMIT_REACHED)
  3. 파일 검증(확장자, 5MB) → 디코딩 → 시트·헤더 행 탐지 → 데이터 행 수 확인   lib
     (415 / 413 / 422: 암호·손상·빈 파일·1,000건 초과. Claude 호출 전에 끝낸다)
  ─ 여기부터 NDJSON 스트림 (200) ─
  4. {stage:"mapping"}     숫자 마스킹한 헤더+샘플 5행 → 컬럼 매핑         services/claude
  5.                       Transaction[] 정규화, 입금·취소·읽을 수 없는 행 제외  lib
  6. {stage:"classifying"} 고유 가맹점명 → 카테고리·구독 여부 분류          services/claude
  7.                       집계·추이·정기결제 탐지                          lib
  8. {stage:"summarizing"} 집계값 → 요약·절약 제안 (숫자 든 문장 제거)       services/claude + lib
  9. analyses insert → 구독 active가 아니면 무료 횟수 조건부 차감(free_analyses_used < 3일 때만 +1)
 10. {type:"done", id} → 클라이언트가 /dashboard/analyses/[id]로 이동
  스트림 중 실패는 {type:"error", error:{code,message}}를 보내고 끝낸다. 저장·차감 없음.
  Claude를 한 번이라도 호출했으면 성공·실패와 관계없이 마지막에 usage_costs에 비용을 기록한다.
  원본 파일과 Transaction[]은 요청이 끝나면 버려진다.

[결제] "구독하기" → POST /api/checkout → Polar 체크아웃(external id = user id) → 결제 → /dashboard?checkout=success
       Polar → POST /api/webhooks/polar (서명 검증) → subscriptions upsert
[해지] "구독 관리" → POST /api/portal → Polar 고객 포털
```

## 패턴
- Server Components 기본. 업로드 폼, 테마 토글, 차트(호버)만 Client Component.
- 결과 화면 컴포넌트는 `AnalysisResult`만 props로 받는다. 결과 페이지, `/demo`, 랜딩 미리보기가 같은 컴포넌트를 쓴다.
- Vercel Web Analytics(`@vercel/analytics`)의 `<Analytics />`는 루트 레이아웃에 한 번 넣는다.
- 대시보드·결과 페이지는 서버 컴포넌트에서 `services/supabase/server.ts`로 직접 조회한다. 조회용 GET API는 만들지 않는다.
- API 라우트는 얇게: 입력 검증 → `lib`·`services` 호출 → 응답. 로직은 `lib`에 둔다.
- 에러 응답은 `{ error: { code: string; message: string } }`. 코드와 문구는 `docs/USER_FLOWS.md` 6장 표에서 한 곳(`src/lib/errors.ts`)에 옮겨 두고 그것만 쓴다.
- 분석 스트림 이벤트: `{type:"stage", stage}` | `{type:"done", id}` | `{type:"error", error}`. 한 줄에 JSON 하나.
- 날짜·시간 표시는 `Asia/Seoul` 기준 포맷 함수 하나로 한다.

## 상태 관리
- 서버 상태는 Server Components와 `router.refresh()`로 다룬다. 클라이언트 상태는 useState만 쓴다. 전역 상태 라이브러리는 쓰지 않는다.
- 결제 직후(`?checkout=success`) 구독이 아직 반영되지 않았으면 클라이언트가 몇 초 간격으로 `router.refresh()`를 최대 30초 동안 반복한다(S5.4).
