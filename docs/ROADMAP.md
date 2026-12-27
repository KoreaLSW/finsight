# 구현 로드맵

5개 Phase, 20개 step. 각 step의 범위·입출력·의존성·시나리오별 테스트·완료 기준은 `phases/<phase>/stepN.md`에 구체화한다(작성 규칙은 `.claude/commands/harness.md`). 단계별 검증 결과에 따라 다음 단계의 작업을 확정한다. 실행 중인 step은 자기 step 파일의 범위만 구현한다.

## Phase 0 — foundation (기반)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | project-setup | Next.js·TypeScript·Tailwind·Vitest 설정, 테마 전환, 루트 레이아웃, 404·500 페이지, 포맷 함수, noindex, 실행 하네스 점검 |
| 1 | domain-fixtures | 핵심 타입, 에러 코드, 사이트 상수(`CONTACT_EMAIL`), SheetJS, 합성 테스트 파일(환불·입출금 부호·개인정보·대용량 경계 사례 포함) |

완료 기준: lint·build·test 실행, API 키 없는 build 성공과 GitHub Actions를 통한 첫 Vercel 배포, 파일 한도와 배포 환경 제약 확인, 하네스 오류 복구·재실행 검증.

## Phase 1 — first-analysis (첫 분석까지)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | file-reading | 파일·내용 검증, CSV·엑셀 읽기(UTF-8/CP949), 헤더·시트 탐지, 거래 수·구조 상한, 민감정보 제거 |
| 1 | transaction-normalize | 금액·날짜 파싱, 입출금 부호·환불·취소·이체 의미 검증, 거래 정규화 및 제외 사유 |
| 2 | analysis-engine | 순지출·카테고리·추이의 정합성, 정기결제 탐지·추정 구분, 인사이트 입력·출력 검증, 안내 코드 |
| 3 | plan-rules | 요금 상수, 토큰 비용·예약액 계산, 사용자 상태 판정, 유효 구독 선택, 요청 제한 규칙 |
| 4 | claude-service | Claude 호출 3종(컬럼 추론·가맹점 분류·요약), 구조화 출력, 호출 상한·시간 제한, 사용량·실패 비용 기록 인터페이스 |
| 5 | auth | Supabase 스키마·RLS·RPC 마이그레이션(예약·완료·실패·만료), `npm run test:db`, Google 로그인(인앱 브라우저 감지·외부 브라우저 안내 포함), 세션 보호, 헤더 |
| 6 | analyses-api | 분석 파이프라인, 요청 멱등성·동시 실행 제한·비용 예약·정산, `POST /api/analyses` NDJSON 스트림, 삭제, 분석 시도 기록 |
| 7 | dashboard-ui | 대시보드·상태 배너, 업로드·진행 단계·실패·이용 제한 안내, 분석 목록, 진행 중 표시 |
| 8 | result-ui | 결과 화면과 차트 컴포넌트(데모·랜딩 재사용), 환불·음수·추정 항목 표현 |

완료 기준: 합성 파일과 개인정보를 제거한 대표 카드·은행 파일 형식 검증, 집계 정합성, 로컬 DB의 사용자 격리 및 동시 요청·중간 실패 검증, Claude 실측 비용과 처리 시간 확인.

## Phase 2 — billing (결제)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | polar-checkout | Polar 서비스, 중복 체크아웃 방지, `POST /api/checkout`, `POST /api/portal` |
| 1 | polar-webhook | 서명 검증, 구독 ID·이벤트 기준 멱등 상태 갱신, 구독 이력, `POST /api/subscription/sync`(실패 복구), 재구독 처리 |
| 2 | plan-ui | 구독하기·구독 관리 버튼, 상태별 카드, 실제 결제 통화·가격, 결제 직후 확인 |
| 3 | compare | 지난 분석과 비교(구독자 전용): 비교 계산, 대상 선택, 결과 화면, 잠금 카드 |

시작 조건: Polar가 이 서비스를 허용한다는 답변(`docs/ops/polar-inquiry.md`의 상태가 `승인`).
완료 기준: Polar 샌드박스에서 신규 결제·취소·실패·갱신·재구독·중복 및 순서가 바뀐 웹훅 확인, 국내 사용자 결제 가능 여부와 수수료·부가세·구독 경제성 검증.

## Phase 3 — acquisition (유입)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | demo-guide | 합성 데이터 샘플 결과와 지난 분석 비교 `/demo`, 내역 받는 법 `/guide` |
| 1 | landing | 랜딩 페이지(`docs/LANDING.md`)와 로그인 CTA 이벤트, 검증된 가격·지원 범위·분석 제한·개인정보 안내 |
| 2 | legal | 이용약관 `/terms`, 개인정보처리방침 `/privacy` 초안, 문의·해지·삭제 및 외부 데이터 처리 안내 |

완료 기준: 모바일·PC·다크/라이트·키보드 접근성, 유입 경로, 확정된 데이터 처리·결제 정책과 문구 일치.

## Phase 4 — launch (출시)
| step | 이름 | 산출물 |
|---|---|---|
| 0 | deploy-prep | Web Analytics, `.env.example` 정리, 환경·비용 상한 설정, 배포 체크리스트 `docs/ops/deploy.md` |
| 1 | scenario-qa | 전체 시나리오 QA·누락 검사, 가설 지표·비용 감시(무료 계정 다중 생성·반복 실패) SQL `docs/ops/metrics.sql`, 배포 환경 통합 검증 및 출시 확인 |

완료 기준: 배포 환경에서 Google 로그인 → 파일 업로드 → 결과 → 결제·구독 확인, 최대 허용 크기·거래 수 파일, 실패 복구와 비용 상한, 개인정보·결제 안내 검증.

## 실행과 검증
```bash
python scripts/execute.py 0-foundation
```
- 각 phase는 실행 시점의 HEAD에서 `feat-<phase>` 브랜치를 만든다. phase를 순서대로 진행하고 완료를 검증한 뒤 main에 합친다. main에 합치면 GitHub Actions가 production에 배포한다(PR은 preview). 진행 상태는 `phases/*/index.json`에 기록한다.
- 실행 전에 하네스의 타임아웃·비정상 종료·상태 오류 처리, 실패 후 재실행, 최대 3회 시도와 `error`·`blocked` 기록을 검증한다. step 완료는 에이전트의 상태 기록과 별개로 `npm run lint`, `npm run build`, `npm run test` 결과로 확인한다.
- 작업 전 워킹 트리를 확인하고 step이 바꾼 파일을 명확히 관리한다. 사용자의 기존 변경이 자동 커밋에 섞이지 않게 한다. Claude 출력(`phases/<phase>/stepN-output.json`)에 비밀키·민감정보가 남지 않게 한다.
- 실제 연동 검증은 담당 phase에서 별도 테스트 환경과 합성 파일로 한다: Phase 1 Anthropic·Supabase, Phase 2 Polar 샌드박스. Vercel 배포는 Phase 0부터 mock 상태로 하고 Phase 4에서 운영 설정으로 전체를 확인한다.
- API 키·외부 인증·수동 설정이 필요한 작업은 step이 `blocked`로 멈추고 사람이 아래 작업을 한 뒤 재실행한다.

## 사람이 해야 할 일
최종 순서와 공식 문서 링크는 Phase 4에서 `docs/ops/deploy.md`로 정리한다.
- **Phase 0** — 개발 환경·Git·Claude Code 실행 환경, Vercel 함수 요청 크기·실행 시간 제약 확인, 배포용 GitHub Secrets(`VERCEL_TOKEN`·`VERCEL_ORG_ID`·`VERCEL_PROJECT_ID`) 등록. Polar에 서비스 허용 여부 문의 발송(`docs/ops/polar-inquiry.md`).
- **Phase 1** — 개인정보를 제거한 카드사·은행 파일 구조 확보, Docker Desktop·Supabase CLI 설치(로컬 DB 테스트), Supabase 테스트 프로젝트·Google OAuth 설정, Anthropic API 키 발급과 합성 파일 비용·시간 실측.
- **Phase 2** — Polar 샌드박스 상품·웹훅 설정, 원화 가격·부가세 포함 설정, 한국 카드·카카오페이·네이버페이 구독 결제와 실제 청구액 확인, 수수료·중복 결제·구독 갱신 검증.
- **Phase 3** — 문의 이메일 확정, 약관·개인정보처리방침 법률 검토(국외 이전·동의·환불·탈퇴·보존 기간 포함), 안내 문구 확정.
- **Phase 4** — Vercel Pro 전환, 출시 시점에 `SITE_INDEXABLE`을 `true`로 변경, 운영 Supabase·Google·Anthropic·Polar·Vercel 설정, 도메인과 환경변수(Production·Preview), Supabase 리다이렉트 URL, Polar 웹훅 URL, 마이그레이션, 비용 상한, Web Analytics, 카카오톡 인앱 브라우저 실기기 확인, 배포 환경 전체 시나리오 확인.
