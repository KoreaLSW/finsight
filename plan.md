# FinSight 계획

카드·은행 거래내역 파일(CSV/엑셀)을 올리면 Claude가 분석해 지출 대시보드를 보여주는 한국 개인 사용자용 SaaS. MVP 범위는 랜딩 → 로그인 → 대시보드(분석) → 결제 → 배포까지다.

이 문서는 전체 계획을 한곳에서 훑어보기 위한 요약이다. 세부 동작의 기준은 아래 "문서 지도"의 원본 문서이고, 내용이 다르면 원본 문서를 따른다. 진행 상태는 `phases/*/index.json`에 자동으로 기록된다.

## 1. 확정된 결정

| 항목 | 결정 | 근거 |
|---|---|---|
| 대상 | 한국 개인 사용자, 한국어 UI, 원화 | PRD |
| 분석 AI | Claude API `claude-opus-5-5` | ADR-003 |
| 저장 | 원본 파일·개별 거래는 저장하지 않고 분석 결과만 저장 | ADR-005 |
| 역할 분담 | 파일 파싱·숫자 계산은 코드, 컬럼 추론·분류·요약 문장만 Claude | ADR-006, 007 |
| 파일 | CSV·xlsx·xls, 한 번에 1개, 5MB·거래 1,000건 이하 | PRD |
| 컬럼 인식 | Claude가 헤더 + 숫자를 가린 샘플 5행으로 추론 | PRD, CLAUDE.md |
| 분석 항목 | 카테고리별 지출(고정 9개), 기간별 추이, 정기결제 탐지, 요약·절약 제안 | PRD |
| 로그인 | Google만 (Supabase Auth) | ADR-002 |
| 요금 | 무료 3회(성공한 분석만 차감) → 월 9,900원 구독 | ADR-004 |
| 구독 한도 | 결제 주기마다 Claude 비용 5,000원까지 무제한 분석 (환율 1달러 = 1,500원 고정, 80%에서 경고) | ADR-010 |
| 결제 | Polar (Merchant of Record), 해지는 Polar 고객 포털 | ADR-004 |
| 화면 | 다크/라이트 전환(첫 방문은 시스템 설정), 무채색 바탕에 데이터만 색 | ADR-009, UI_GUIDE |
| 측정 | Vercel Web Analytics(페이지 방문만) + DB·서버 로그 | ADR-011 |
| 테스트 데이터 | 실제 내역 없음. 합성 파일을 `tests/fixtures/`에 만들어 사용 | CLAUDE.md |
| 스택 | Next.js App Router + TypeScript strict, Tailwind, next-themes, Recharts, Supabase, Vitest, Vercel | CLAUDE.md |

## 2. 사용자 여정

```
유입 → 랜딩 /  (샘플 결과 /demo, 내역 받는 법 /guide)
  → 로그인 /login → Google
  → 대시보드 /dashboard
       ├─ 파일 업로드 → 분석 진행(단계 표시) → 결과 /dashboard/analyses/[id]
       ├─ 지난 분석 열기·삭제
       ├─ 구독하기 → Polar 체크아웃 → /dashboard?checkout=success
       └─ 구독 관리 → Polar 고객 포털
```

- 사용자 상태 7가지: 무료, 무료 소진, 구독 중, 해지 예약, 이용 한도 도달, 결제 실패, 해지됨. 상태마다 업로드 가능 여부와 대시보드 문구가 다르다 (USER_FLOWS 3장).
- 시나리오는 여정 7개(J1~J7)에 78개(S1.1~), 에러 코드는 17개다 (USER_FLOWS 4·6장). step 파일과 테스트 이름이 시나리오 ID를 참조한다.

## 3. 검증할 가설

| ID | 가설 | 지표 |
|---|---|---|
| H1 | 사람들은 자기 지출이 어디로 가는지 알고 싶어 한다 | 랜딩 → 로그인 전환율 |
| H2 | 파일을 직접 내려받는 수고를 감수한다 | 가입자 중 첫 분석 완료 비율 |
| H3 | "원본 비저장" 설명이면 금융 파일을 올린다 | /demo 방문 후 로그인 비율 |
| H4 | 컬럼 추론으로 대부분의 카드사·은행 파일을 처리한다 | 분석 성공률, 실패 코드 분포 |
| H5 | 정기결제 탐지·절약 제안이 재방문 이유가 된다 | 2회 이상 분석한 사용자 비율 |
| H6 | 무료 3회를 다 쓴 사용자 일부는 구독한다 | 무료 소진 → 구독 전환율 |
| H7 | 해외 결제 대행(Polar)으로도 결제가 된다 | 체크아웃 시작 대비 결제 완료율 |
| H8 | 구독자는 매달 다시 와서 분석한다 | 구독자 월 분석 수, 해지율 |

지표 쿼리는 Phase 4에서 `docs/ops/metrics.sql`로 만든다.

## 4. 구현 로드맵

Phase 5개, step 19개. 각 step은 `phases/<phase>/stepN.md`에 작업·완료 기준(`npm run lint`, `build`, `test`)·금지사항이 있다.

### Phase 0 — foundation (기반)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | project-setup | Next.js·TypeScript·Tailwind·Vitest 설정, 테마 전환, 루트 레이아웃, 404·500 페이지, 포맷 함수 |
| 1 | domain-fixtures | 핵심 타입, 에러 코드, 사이트 상수(`CONTACT_EMAIL`), SheetJS, 합성 테스트 파일 |

### Phase 1 — first-analysis (첫 분석까지)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | file-reading | 파일 검증, CSV·엑셀 읽기(UTF-8/CP949), 헤더 행 탐지, 샘플 마스킹 |
| 1 | transaction-normalize | 금액·날짜 파싱, 거래 정규화(입금·취소·읽을 수 없는 행 처리) |
| 2 | analysis-engine | 집계, 추이, 정기결제 탐지, 인사이트 입력·정리, 결과 안내 문구 |
| 3 | plan-rules | 요금 상수, 비용 계산, 사용자 상태 판정, 이용 가능 판정 |
| 4 | claude-service | Claude 호출 3종(컬럼 추론·가맹점 분류·요약), 구조화 출력, 토큰 비용 |
| 5 | auth | Supabase 스키마·RLS 마이그레이션, Google 로그인, 미들웨어, 헤더 |
| 6 | analyses-api | 분석 파이프라인, DB 접근, `POST /api/analyses` NDJSON 스트림, 삭제 |
| 7 | dashboard-ui | 대시보드 페이지, 상태 표시, 업로드·진행 단계, 분석 목록 |
| 8 | result-ui | 결과 페이지와 차트 컴포넌트(데모·랜딩에서 재사용) |

### Phase 2 — billing (결제)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | polar-checkout | Polar 서비스, `POST /api/checkout`, `POST /api/portal` |
| 1 | polar-webhook | 서명 검증 웹훅, 구독 상태 upsert(오래된 이벤트 무시) |
| 2 | plan-ui | 구독하기·구독 관리 버튼, 상태별 카드, 결제 직후 확인 |

### Phase 3 — acquisition (유입)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | demo-guide | 샘플 결과 `/demo`, 내역 받는 법 `/guide` |
| 1 | landing | 랜딩 페이지(문구는 LANDING.md 그대로) |
| 2 | legal | 이용약관 `/terms`, 개인정보처리방침 `/privacy` 초안 |

### Phase 4 — launch (출시)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | deploy-prep | Web Analytics, `.env.example` 정리, 배포 체크리스트 `docs/ops/deploy.md` |
| 1 | scenario-qa | 수동 QA 체크리스트, 시나리오 누락 검사 테스트, 가설 지표 SQL |

## 5. 실행 방법

```bash
python scripts/execute.py 0-foundation
```

- 각 phase는 실행 시점의 HEAD에서 `feat-<phase>` 브랜치를 만든다. phase를 순서대로 실행하고, 끝나면 main에 합친 뒤 다음 phase를 실행한다.
- step이 실패하면 최대 3번 다시 시도하고, 그래도 안 되면 `error`, 사람이 해야 할 일이 있으면 `blocked`로 index.json에 남기고 멈춘다.
- 각 step의 Claude 출력은 `phases/<phase>/stepN-output.json`에 남는다.
- 테스트는 Claude·Polar·Supabase를 모킹하므로 API 키 없이 Phase 0~4를 진행할 수 있다.

## 6. 사람이 해야 할 일

출시 전에 직접 해야 한다. 순서와 공식 문서 링크는 Phase 4에서 `docs/ops/deploy.md`로 정리된다.

- **Supabase**: 프로젝트 생성, 마이그레이션 적용, Google 로그인 공급자, Redirect URL 설정
- **Google Cloud**: OAuth 동의 화면(개인정보처리방침 URL 필요), OAuth 클라이언트
- **Anthropic**: API 키 발급
- **Polar**: 샌드박스에서 상품(월 9,900원)·웹훅 설정 → 출시 때 운영 조직에서 반복, `POLAR_SERVER=production`
- **Vercel**: 프로젝트 연결, 환경변수, 함수 실행 시간이 맞는 플랜 확인, Web Analytics, 도메인
- **출시 전 확인**: 문의 이메일 교체, 약관·처리방침 법률 검토, 카카오톡 인앱 브라우저 동작 확인

## 7. 아직 정하지 않은 것

| 항목 | 현재 처리 | 정할 때 |
|---|---|---|
| Polar의 원화 가격·국내 카드 지원 | 확인 전까지 해외결제 안내 문구를 넣지 않음. 원화가 안 되면 9,900원에 맞춘 USD 가격 | Polar 설정 시 |
| 문의 이메일 | `src/lib/site.ts`의 `CONTACT_EMAIL`에 임시값 `contact@example.com` | 출시 전 |
| 약관·처리방침 | Claude가 쓴 초안 | 출시 전 법률 검토 |
| 도메인 | 미정 | 배포 시 |

## 8. MVP에서 제외

금융사 API 자동 연동, 여러 파일 합치기, 예산·알림, PDF·이미지(OCR), 카카오·이메일 로그인, 다국어, 모바일 앱, 거래 원본 저장·재분석, 카테고리 수동 수정, 결과 내보내기, '이체·금융' 카테고리, 공유, 관리자 화면, 지난 분석과 비교.

## 9. 감수한 위험

- 여러 Google 계정으로 무료 횟수를 반복해서 쓸 수 있다.
- 두 탭에서 동시에 분석하면 무료 분석이 1회 더 생길 수 있다.
- 같은 파일을 다시 분석해도 차감된다.
- 한도는 분석 시작 때만 판정하므로 마지막 1회만큼 한도를 넘을 수 있다.
- 고정 환율이라 실제 Claude 비용과 차이가 날 수 있다.

## 10. 문서 지도

| 문서 | 내용 |
|---|---|
| `CLAUDE.md` | 기술 스택, 반드시 지킬 규칙(비밀키·데이터 저장·Claude 전송 범위), TDD |
| `docs/PRD.md` | 기능 요구사항, 개인정보 요구사항, 제외 범위 |
| `docs/USER_FLOWS.md` | 페르소나, 가설, 사용자 상태, 시나리오 78개, 에러 코드 17개 |
| `docs/ARCHITECTURE.md` | 디렉토리 구조, 타입, DB 스키마, 데이터 흐름 |
| `docs/ADR.md` | 기술 결정 11개와 이유 |
| `docs/UI_GUIDE.md` | 색상, 차트, 컴포넌트, 하지 말아야 할 스타일 |
| `docs/LANDING.md` | 랜딩 페이지 문구 |
| `phases/` | 실행할 step 파일과 진행 상태 |
