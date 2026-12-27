# Step 0: project-setup

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- /CLAUDE.md
- /docs/ARCHITECTURE.md (§1 구조, §2 테스트 배치, §10 환경변수, §11 패턴, §12 배포)
- /docs/ADR.md (ADR-001, ADR-011, ADR-012)
- /docs/UI_GUIDE.md (테마, 색상, 레이아웃, 타이포그래피, 접근성)
- /docs/ROADMAP.md (실행과 검증)
- scripts/execute.py, scripts/test_execute.py
- scripts/hooks/tdd-guard.sh — `package.json`이 생기면 `src/`의 구현 파일은 테스트가 먼저 있어야 편집할 수 있다. `components/`, `types/`, `page.tsx`, `layout.tsx`, `error.tsx`, `not-found.tsx`, 설정 파일은 예외
- .github/workflows/deploy.yml, vercel.json

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라. 문서와 다르게 구현해야 하면 임의로 바꾸지 말고 `blocked`로 멈춰라.

## 작업

저장소 루트에 Next.js 앱을 만든다. 기존 파일은 지우거나 옮기지 않는다.

1. **Next.js**: App Router, `src/`, TypeScript strict, ESLint, Tailwind CSS, alias `@/*`. create-next-app이 비어 있지 않은 폴더를 거부하면 임시 폴더에 만든 뒤 필요한 파일만 옮긴다. `package-lock.json`을 만든다(배포 워크플로의 npm 캐시에 필요).
2. **.gitignore**: 기존 항목을 유지하고 필요한 항목만 더한다. `__pycache__/`와 `.pytest_cache/`도 넣는다.
3. **scripts**: `dev`, `build`, `lint`, `test`(`vitest run`). `tests/db/`는 `npm run test`에서 제외한다.
4. **Vitest**: `@/` alias가 동작하고, `server-only`는 빈 모듈로 대체해 서버 모듈도 테스트할 수 있게 한다.
5. **테마**: `globals.css`에 UI_GUIDE 색상 변수를 `:root`와 `.dark`로 정의. next-themes(`attribute="class"`, 기본 `system`). `src/components/ui/ThemeToggle.tsx`(client, lucide-react, `aria-label`).
6. **루트 레이아웃**: `<html lang="ko" suppressHydrationWarning>`, UI_GUIDE 글꼴, `src/components/ui/SiteHeader.tsx`(왼쪽 "FinSight" → `/`, 오른쪽 ThemeToggle).
7. **사이트 상수** `src/lib/site.ts`(TDD): `CONTACT_EMAIL = "contact@example.com"`, `SITE_INDEXABLE = false`, `siteRobots(indexable: boolean): { index: boolean; follow: boolean }`. 루트 metadata의 `robots`에 쓴다(ARCHITECTURE §11 검색 노출).
8. `src/app/page.tsx`는 "FinSight" 제목만 있는 임시 홈. `not-found.tsx`, `error.tsx`에는 홈·대시보드 링크.
9. **포맷 함수** `src/lib/format.ts`(TDD):
   ```ts
   export function formatKRW(amount: number): string;        // 12,345원 / -12,345원
   export function formatDeltaKRW(delta: number): string;    // +12,345원 / -12,345원 / 변화 없음
   export function formatPercent(ratio: number): string;     // 0.1234 → 12.3%
   export function formatDateKST(iso: string): string;       // 2026.11.03
   export function formatMonthDayKST(iso: string): string;   // 11월 3일
   export function formatMonthDayTimeKST(iso: string): string; // 11월 3일 14:22
   ```
   UTC 자정 전후 값으로 Asia/Seoul 변환을 테스트한다.
10. **하네스 점검** `scripts/execute.py`(TDD, `scripts/test_execute.py`에 테스트 추가). ROADMAP "실행과 검증"의 조건 중 빠진 것만 채운다:
    - Claude 호출이 타임아웃되거나 비정상 종료하면 예외로 죽지 않고 실패한 시도로 처리한다(최대 3회 후 `error`).
    - step이 `completed`로 기록돼도 `package.json`이 있으면 `npm run lint`, `npm run build`, `npm run test`를 직접 실행해 확인하고, 실패하면 그 출력 끝부분을 오류로 넘겨 다시 시도한다. Windows의 `npm.cmd`도 찾는다.
    - 시작할 때 `phases/` 밖에 커밋되지 않은 변경이 있으면 이유를 출력하고 중단한다(사용자 변경이 자동 커밋에 섞이지 않게).

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
python -m pytest scripts -q
```

## 검증 절차

1. 위 AC 커맨드를 실행한다. `npm run build`는 환경변수 없이 성공해야 한다.
2. 아키텍처 체크리스트를 확인한다:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/0-foundation/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- Supabase·Anthropic·Polar·Recharts·SheetJS를 설치하지 마라. 이유: 쓰는 step에서 설치한다.
- 랜딩·로그인·대시보드를 만들지 마라. 이유: 이후 step의 범위다.
- 컴포넌트에 hex 색상을 쓰지 마라. 이유: CSS 변수만 허용한다(UI_GUIDE).
- 배포를 실행하거나 GitHub·Vercel 설정을 바꾸지 마라. 이유: 사람이 main에 합칠 때 워크플로가 배포한다.
- 기존 테스트를 깨뜨리지 마라.
