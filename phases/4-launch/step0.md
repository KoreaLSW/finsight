# Step 0: deploy-prep

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ROADMAP.md (사람이 해야 할 일)
- /docs/ARCHITECTURE.md (§7 요청 제한, §8 상품 설정, §10, §11 검색 노출, §12)
- /docs/PRD.md (아직 정하지 않은 것)
- .env.example, .github/workflows/deploy.yml, vercel.json, supabase/migrations/, src/lib/site.ts, docs/ops/

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. `.env.example`의 모든 변수에 한 줄 설명을 달고, 코드가 읽는 이름과 정확히 일치하는지 테스트한다. 환경변수 없이 `npm run build`가 성공하는지 확인한다.
2. **배포 체크리스트** `docs/ops/deploy.md`: 사람이 위에서 아래로 따라 하게 쓴다. 메뉴 이름은 공식 문서에서 확인한 것만 쓰고 링크를 단다.
   - GitHub Secrets 3개, Vercel 환경변수(Production·Preview 분리)와 Pro 전환. 무료 플랜의 상업적 이용 제한은 약관 링크로 다시 확인한다.
   - Supabase: 프로젝트, 마이그레이션, Google 공급자, Site URL·Redirect URL. Google Cloud: 동의 화면, OAuth 클라이언트.
   - Anthropic: 키, 사용 한도, `npm run measure` 실행 결과로 분류 모델·호출 상한·일일 상한 확정, 30일 보존 조건 확인.
   - Polar: 문의 결과, 조직 심사, 기본 통화 KRW, 원화 9,900원, 세금 포함, "Allow multiple subscriptions" 꺼짐 확인, 웹훅 주소와 이벤트(연속 10회 실패하면 엔드포인트가 비활성화됨), 샌드박스에서 운영으로 전환, 실제 청구액과 명세서 표시 확인.
   - 출시 직전: `CONTACT_EMAIL`, 법률 검토와 `docs/ops/legal-open-items.md`, LANDING.md의 `{확인 필요}`, 카카오톡 인앱 브라우저 실기기 확인.
   - 맨 마지막: `SITE_INDEXABLE = true`로 바꾸고 배포한 뒤 응답 HTML에 noindex가 없는지 확인.
   - 되돌리기: 이전 Vercel 배포로 되돌리는 방법과 `DAILY_CLAUDE_BUDGET_KRW`를 비워 분석을 멈추는 방법.
3. 체크리스트에서 이미 끝난 항목(예: 문의 답변)은 저장소에서 확인되는 것만 표시한다.

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
```

## 검증 절차

1. 위 AC 커맨드를 실행한다. `npm run build`는 환경변수 없이 성공해야 한다.
2. 아키텍처 체크리스트를 확인한다:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/4-launch/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- `SITE_INDEXABLE`을 `true`로 바꾸지 마라. 이유: 출시 시점은 사람이 정한다.
- 실제 배포·키 발급·외부 설정을 하지 마라. 이유: 사람의 계정이 필요하다. 그 이유로 `blocked`로 멈추지도 마라.
- `docs/` 최상위에 새 `.md`를 만들지 마라. 이유: 최상위 문서는 모든 step 프롬프트에 들어간다. `docs/ops/`에 둔다.
- 기존 테스트를 깨뜨리지 마라.
