# Step 2: legal

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/PRD.md (개인정보와 보안, 요금과 결제)
- /docs/ARCHITECTURE.md (§4 저장 항목과 외래 키, §6, §9)
- /docs/USER_FLOWS.md (J6, §3)
- /docs/ADR.md (ADR-003, ADR-004, ADR-010)
- supabase/migrations/, src/lib/site.ts, src/app/login/page.tsx

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

1. **이용약관** `src/app/terms/page.tsx`: 서비스 내용(참고용 분석이며 투자·세무 조언이 아님), 계정, 무료 3회와 구독(가격·한도·갱신·해지, 구독자 전용 비교 기능), 환불·청약철회(`{법률 검토 필요}`), 금지 행위(타인의 거래내역 업로드 등), 책임 제한, 문의, 시행일 자리표시.
2. **개인정보처리방침** `src/app/privacy/page.tsx`: 마이그레이션의 실제 컬럼과 대조해 쓴다.
   - 저장하는 것: 계정 정보, 집계 결과, 요약, 정기결제 가맹점명, 표시용 이름, 분석 시도·비용 기록, 구독 정보. 저장하지 않는 것: 원본 파일, 개별 거래, 원래 파일 이름.
   - 처리 위탁·국외 이전 표: Anthropic, Polar, Supabase, Vercel별 항목·목적·국가·보존 기간. 공식 문서에서 확인하지 못한 값은 `{확인 필요}`로 둔다.
   - Anthropic: 보내는 3가지(가린 표 모양, 정제한 가맹점명, 집계값)와 **입력·출력이 30일간 보존될 수 있음**. `https://platform.claude.com/docs/en/manage-claude/api-and-data-retention`에서 다시 확인하고 FinSight의 원본 비저장과 구분해 적는다.
   - 삭제와 탈퇴: 결과는 직접 삭제, 계정은 문의 이메일. 비용·지표 기록은 사용자 연결 없이 남는다(S6.1).
3. 두 파일 맨 위에 "법률 검토 전 초안" 주석을 단다. 남은 자리표시는 `docs/ops/legal-open-items.md`에 모은다.
4. 랜딩 푸터와 로그인 화면의 링크를 확인한다.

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
3. 결과에 따라 `phases/3-acquisition/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- 하지 않는 처리를 적거나 하는 처리를 빼지 마라. 이유: 처리방침은 실제 동작과 같아야 한다.
- "어디에도 저장되지 않는다"고 쓰지 마라. 이유: Anthropic에 보낸 일부 정보는 보존될 수 있다.
- 법률 검토를 마친 것처럼 표시하지 마라. 이유: 초안이다.
- 기존 테스트를 깨뜨리지 마라.
