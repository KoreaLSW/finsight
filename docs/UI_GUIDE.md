# UI 디자인 가이드

## 디자인 원칙
1. 도구처럼 보여야 한다. 숫자가 주인공이고 장식은 없다.
2. 숫자는 정확하고 읽기 쉽게. 금액은 `12,345원`(`Intl.NumberFormat("ko-KR")`). 표·축처럼 세로로 정렬되는 숫자는 `tabular-nums`.
3. 신뢰를 화면에서 보여준다. 업로드 영역 바로 아래에 "원본 파일은 저장되지 않습니다"를 항상 표시한다.

## AI 슬롭 안티패턴 — 하지 마라
| 금지 사항 | 이유 |
|-----------|------|
| backdrop-filter: blur() | glass morphism은 AI 템플릿의 가장 흔한 징후 |
| gradient-text (배경 그라데이션 텍스트) | AI가 만든 SaaS 랜딩의 1번 특징 |
| "Powered by AI" 배지 | 기능이 아니라 장식. 사용자에게 가치 없음 |
| box-shadow 글로우 애니메이션 | 네온 글로우 = AI 슬롭 |
| 보라/인디고 브랜드 색상 | "AI = 보라색" 클리셰 |
| 모든 카드에 동일한 rounded-2xl | 균일한 둥근 모서리는 템플릿 느낌 |
| 배경 gradient orb (blur-3xl 원형) | 모든 AI 랜딩 페이지에 있는 장식 |

## 테마
- next-themes, `attribute="class"`, 기본 `system`. 헤더의 토글 버튼으로 라이트 ↔ 다크 전환.
- 모든 색은 `globals.css`에 CSS 변수로 정의하고(`:root` = 라이트, `.dark` = 다크) Tailwind 유틸리티로 참조한다. 컴포넌트에 hex를 직접 쓰지 말 것.

## 색상
### 바탕·텍스트
| 변수 | 용도 | 라이트 | 다크 |
|------|------|--------|------|
| `--page` | 페이지 배경 | `#f9f9f9` | `#0b0b0b` |
| `--surface` | 카드·차트 표면 | `#ffffff` | `#191919` |
| `--border` | 테두리(헤어라인) | `rgba(11,11,11,0.10)` | `rgba(255,255,255,0.10)` |
| `--text` | 주 텍스트, 숫자 | `#191919` | `#efefef` |
| `--text-muted` | 보조 텍스트, 축 라벨, 범례 | `#666666` | `#9c9c9c` |

### 데이터 색상
| 변수 | 용도 | 라이트 | 다크 |
|------|------|--------|------|
| `--data` | 차트 막대·선 (단일 계열) | `#257de0` | `#338ced` |
| `--grid` | 그리드 선 | `#e7e7e7` | `#303030` |
| `--axis` | 기준선·축 | `#c2c2c2` | `#474747` |

### 상태 색상
| 변수 | 용도 | 라이트 | 다크 |
|------|------|--------|------|
| `--success` | 성공 텍스트 | `#006c10` | `#53c556` |
| `--warning` | 경고(무료 횟수 소진 임박 등) | `#fbb315` | `#fbb315` |
| `--error` | 오류 | `#dc3c3d` | `#dc3c3d` |

- 상태 색은 아이콘 + 문구와 함께 쓴다. 색만으로 의미를 전달하지 말 것.
- 값은 dataviz 기준 팔레트에서 가져왔고, 위 표면색 기준으로 대비가 검증돼 있다. 바꾸면 대비를 다시 확인할 것.

## 차트
| 분석 | 형태 |
|------|------|
| 요약 수치 | 차트가 아닌 숫자 타일 3개 (총 지출, 거래 건수, 정기결제 월 합계) |
| 카테고리별 지출 | 가로 막대, 금액 내림차순, 막대마다 카테고리명·금액·비율 직접 표기. 단일 색 `--data`. 범례 없음 |
| 기간별 추이 | 세로 막대(일별) 또는 선(월별), 단일 색 `--data`. 호버 시 날짜·금액 툴팁 |
| 정기결제 | 차트 없이 표 (가맹점, 월 금액, 횟수) |
| 요약·절약 제안 | 본문 텍스트와 목록 |

- 막대 끝은 4px 둥글게, 선은 2px, y축은 0에서 시작, 그리드는 가로선만 `--grid`.
- 값 라벨·축 텍스트는 `--text`/`--text-muted`. 데이터 색으로 글자를 칠하지 말 것.
- 이중 y축 금지.

## 컴포넌트
### 카드
```
rounded-md border border-[var(--border)] bg-[var(--surface)] p-5
```
- 숫자 타일만 `rounded-sm`. 모든 카드를 같은 반경으로 맞추지 않는다.

### 버튼
```
Primary: rounded-md bg-[var(--text)] text-[var(--surface)] px-4 py-2 text-sm font-medium hover:opacity-90
Text:    text-sm text-[var(--text-muted)] hover:text-[var(--text)]
```

### 파일 업로드 영역
```
rounded-md border border-dashed border-[var(--border)] bg-[var(--surface)] px-6 py-10
```
- 드래그앤드롭 + 클릭 선택. 허용 형식과 한도(CSV·xlsx·xls, 5MB, 1,000건)를 영역 안에 적는다.
- 분석 중에는 단계 문구를 보여준다: "파일 읽는 중" → "열 구성 확인 중" → "분류 중" → "요약 작성 중".

## 레이아웃
- 전체 너비: `max-w-5xl mx-auto px-6`
- 정렬: 좌측 정렬 기본. 랜딩 히어로도 좌측 정렬.
- 간격: 카드 사이 `gap-4`, 섹션 사이 `space-y-10`
- 헤더: 좌측 "FinSight" 텍스트 로고, 우측 테마 토글 + 로그인/계정 메뉴

## 타이포그래피
- 글꼴: `system-ui, -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif`. 웹폰트를 쓰지 않는다.

| 용도 | 스타일 |
|------|--------|
| 랜딩 히어로 제목 | `text-4xl font-semibold tracking-tight` |
| 페이지 제목 | `text-2xl font-semibold` |
| 카드 제목 | `text-sm font-medium text-[var(--text-muted)]` |
| 숫자 타일 값 | `text-3xl font-semibold` |
| 본문 | `text-sm leading-relaxed` |

## 애니메이션
- 허용: 분석 진행 표시의 스피너, 툴팁 fade-in(0.15s)
- 그 외 모든 애니메이션 금지 (스크롤 등장 효과, 호버 확대 포함)

## 아이콘
- lucide-react, `strokeWidth={1.5}`, 16~20px
- 아이콘 컨테이너(둥근 배경 박스)로 감싸지 않는다
