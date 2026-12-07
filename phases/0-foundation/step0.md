# Step 0: project-setup

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/CLAUDE.md`
- `/docs/ARCHITECTURE.md` (디렉토리 구조, 패턴)
- `/docs/ADR.md` (ADR-001, ADR-008, ADR-009)
- `/docs/UI_GUIDE.md` (테마, 색상, 레이아웃, 타이포그래피)
- `/docs/USER_FLOWS.md` 5장 (공통 요구사항)
- `/scripts/hooks/tdd-guard.sh` — `package.json`이 생긴 순간부터 `src/` 아래 `.ts/.tsx` 구현 파일은 같은 폴더에 `*.test.ts(x)`가 먼저 있어야 편집할 수 있다(`components/`, `types/`, `page.tsx`, `layout.tsx`, `error.tsx`, `not-found.tsx`, 설정 파일은 예외).

## 작업

저장소 루트에 Next.js 앱을 만든다. 기존 파일(`CLAUDE.md`, `docs/`, `scripts/`, `.claude/`, `phases/`)은 그대로 둔다.

1. **Next.js**: App Router, `src/` 디렉토리, TypeScript strict, ESLint, Tailwind CSS, import alias `@/*`. create-next-app이 비어 있지 않은 폴더를 거부하면 임시 폴더에 만든 뒤 필요한 파일만 옮겨도 된다. `.gitignore`는 기존 항목을 지우지 말고 필요한 항목만 합친다.
2. **Vitest**: `npm run test`는 `vitest run`. `@/` alias가 테스트에서도 동작해야 한다. 테스트는 대상 파일 옆 `*.test.ts`.
3. **scripts**: `dev`, `build`, `lint`, `test`.
4. **디렉토리**: `src/app`, `src/components/ui`, `src/lib`, `src/services`, `src/types`, `tests/fixtures` (빈 폴더에는 `.gitkeep`).
5. **테마**
   - `src/app/globals.css`: UI_GUIDE 색상 표의 모든 변수를 `:root`(라이트)와 `.dark`(다크)에 정의한다.
   - next-themes `ThemeProvider`(`attribute="class"`, `defaultTheme="system"`, `enableSystem`)를 루트 레이아웃에 둔다. `<html suppressHydrationWarning>`.
   - `src/components/ui/ThemeToggle.tsx`(client): 라이트 ↔ 다크 전환 버튼. lucide-react 아이콘, `aria-label="테마 전환"`.
6. **루트 레이아웃** `src/app/layout.tsx`: `<html lang="ko">`, UI_GUIDE 글꼴 스택(웹폰트 없음), 배경 `var(--page)`, 글자색 `var(--text)`, metadata title "FinSight".
   - `src/components/ui/SiteHeader.tsx`: 좌측 "FinSight" 텍스트 로고(→ `/`), 우측 ThemeToggle. 로그인 관련 버튼은 넣지 않는다(Phase 1 auth step).
7. `src/app/page.tsx`: 임시 홈. "FinSight" 제목 한 줄만(랜딩은 Phase 3).
8. `src/app/not-found.tsx`, `src/app/error.tsx`: 오류 문구와 홈(`/`)·대시보드(`/dashboard`) 링크.
9. **포맷 함수** `src/lib/format.ts` (TDD: `src/lib/format.test.ts`를 먼저 작성):
   ```ts
   export function formatKRW(amount: number): string;            // 12345 → "12,345원", -5000 → "-5,000원"
   export function formatDateKST(date: Date | string): string;   // "2026년 12월 7일"
   export function formatMonthDayKST(date: Date | string): string; // "12월 7일"
   ```
   - 날짜 함수는 실행 환경 시간대와 무관하게 Asia/Seoul 기준이어야 한다. 테스트에 `"2026-12-06T16:00:00Z"` → `"2026년 12월 7일"` 사례를 넣는다.

## Acceptance Criteria

```bash
npm run lint
npm run build
npm run test
```

## 검증 절차

1. 위 AC 커맨드를 실행한다.
2. 아키텍처 체크리스트를 확인한다:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/0-foundation/index.json`의 해당 step을 업데이트한다:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 (API 키, 외부 인증, 수동 설정 등) → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- Supabase·Anthropic·Polar·Recharts·SheetJS 패키지를 설치하지 마라. 이유: 각각을 쓰는 step에서 설치한다.
- 랜딩·대시보드·로그인 페이지를 만들지 마라. 이유: 이후 step의 범위다.
- 컴포넌트에 hex 색상을 직접 쓰지 마라. 이유: UI_GUIDE는 CSS 변수만 허용한다.
- `docs/`, `CLAUDE.md`, `scripts/`, `.claude/`를 수정하지 마라. 이유: 설계 문서와 하네스는 이 step의 산출물이 아니다.
- 기존 테스트를 깨뜨리지 마라.
