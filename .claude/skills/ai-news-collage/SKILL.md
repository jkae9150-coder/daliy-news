---
name: ai-news-collage
description: 최근 24시간 AI 산업 뉴스를 The Economist·NYT 등 탑티어 매체 중심으로 찾아 10개로 추리고, 콜라주 레이아웃의 단일 HTML 파일로 만든다. "AI 뉴스 콜라주", "오늘 AI 뉴스 10개", "AI 뉴스 클리핑 HTML" 요청 시 사용.
---

# AI 뉴스 콜라주 (1일치 · 10건 · 탑티어)

## 목적
경영진·실무자가 5분 안에 "어제 AI 산업에서 무슨 일이 있었고, 우리 회사에 무슨 의미인가"를 파악하게 한다.
뉴스 나열이 아니라 **판단 재료**를 주는 것이 목표다.

## 1. 수집 규칙

**기간**: 실행 시점 기준 최근 24시간(최대 36시간까지 허용, 넘으면 제외). 날짜는 반드시 기사 본문/메타데이터로 확인한다.

**매체 우선순위**
- Tier 1 (우선): The Economist, The New York Times
- Tier 1 보완 (Tier 1만으로 10건이 안 될 때): Financial Times, Wall Street Journal, Reuters, Bloomberg
- 그 외 매체는 쓰지 않는다. 10건을 못 채우면 **억지로 채우지 말고** 부족한 수와 이유를 HTML 하단과 답변에 밝힌다.

**수집 경로 0순위: `feeds.json`**
- 저장소 루트에 `feeds.json`이 있으면(GitHub Actions 매일 06:00 KST 실행) 그것만 후보로 쓴다. `scripts/fetch_feeds.py`가 두 매체 RSS 23개에서 최근 36시간 AI 관련 기사를 미리 걸러 둔 파일이다.
- 로컬에서도 `py scripts/fetch_feeds.py feeds.json 36`으로 같은 파일을 만들 수 있다.
- 후보에는 키워드 오탐(AI와 무관한 기사)이 섞일 수 있다. 제목과 설명을 보고 직접 거른다. `counts`가 0인 매체와 `errors`에 있는 피드 실패 내역은 푸터의 수집 한계에 그대로 적는다.
- 파일명과 기준 날짜는 실행 프롬프트가 준 값을 그대로 쓴다(KST 날짜).

**수집 방법 (feeds.json이 없을 때 · 2026-12-17 테스트로 확인됨)**
- ❌ WebSearch의 `allowed_domains`에 nytimes.com·economist.com·reuters.com·ft.com·wsj.com을 넣으면 400 에러가 난다. 쓰지 말 것.
- ❌ 두 매체 기사·섹션 페이지는 브라우저로 열어도 DataDome CAPTCHA가 뜬다. CAPTCHA는 우회하지 않는다.
- ✅ **공식 RSS는 열린다.** 브라우저 도구로 RSS 하나를 연 뒤(`attestation: user_requested_site`), 같은 출처에서 `javascript_tool`의 fetch+DOMParser로 여러 피드를 한 번에 파싱한다. 결과는 제목·링크·pubDate·description만 남긴다.
  - NYT: `https://rss.nytimes.com/services/xml/rss/nyt/{Technology,Business,DealBook,HomePage,World,US,Opinion,MediaandAdvertising}.xml`
  - Economist: `https://www.economist.com/{science-and-technology,business,finance-and-economics,leaders,briefing,international,united-states,china,europe,asia,britain,graphic-detail,the-world-this-week}/rss.xml`
  - 필터: pubDate가 기준 시각 −36h 이후이고, 제목+설명에 `A\.I\.|artificial|Nvidia|OpenAI|Anthropic|chip|data center|chatbot`가 들어간 것만 남긴다.
- 보완(배경 사실 확인용): 도메인 필터 없이 WebSearch를 돌려 2차 보도(CNBC·Yahoo Finance 등이 Reuters를 인용한 기사)로 맥락을 확인한다. 이 경우 HTML 출처에 "보충"으로 따로 표기한다.
- 본문은 못 읽는다고 가정한다. 요약은 RSS 제목·리드와 확인된 2차 보도 범위에서만 쓴다. 기사가 한 줄 리드뿐이면 요약도 2줄로 끝낸다. 내용을 지어내서 3줄을 채우지 않는다.

**선별 기준 (10건)**
1. 산업 영향도: 자본(투자·M&A·실적), 규제·정책, 인프라(칩·전력·데이터센터), 빅테크 전략, 노동·산업 적용
2. 주제 중복 제거: 같은 사건은 1건만, 가장 깊이 있는 매체 기사 채택
3. 매체 균형: 가능하면 Economist·NYT 합쳐 절반 이상

## 2. 기사별 작성 항목
- 원제(영문) + 한국어 제목
- 요약 2~3줄 (사실만, 수치 포함, 확인된 범위까지만)
- **So what** 1줄: 기업 실무/성과 관점에서의 시사점 (추측이면 "가능성" 명시)
- 매체명, 게시일, 원문 URL, 카테고리 태그(자본/규제/인프라/빅테크/산업적용/사회)

## 3. HTML 콜라주 규격
- 단일 `.html` 파일, 외부 의존성 없음(웹폰트 CDN 정도만 허용, 없어도 깨지지 않게 폴백 지정).
- 레이아웃: CSS Grid 기반 비정형 콜라주. 1위 기사는 2×2 대형 타일, 2~3위는 가로 2칸, 나머지는 1칸. `grid-auto-flow: dense`.
- 시각 언어: 신문 스크랩 느낌. 종이색 배경, 타일마다 살짝 다른 회전(-1.5°~1.5°), 마스킹테이프 장식, 세리프 헤드라인. 매체별 액센트(Economist 빨강 #E3120B, NYT 검정 #121212, 기타 네이비).
- 호버 시 회전 0°·확대. 모바일(<720px)에서는 1열, 회전 제거.
- 상단: 제목, 기준 날짜/시간(KST), 매체 분포 요약. 하단: 출처 목록, 수집 한계 고지.
- 각 타일 전체가 원문 링크(`target="_blank" rel="noopener"`).
- 이미지 크롤링은 하지 않는다(저작권·깨짐 위험). 대신 카테고리별 색 블록/큰 숫자로 시각 리듬을 만든다.

## 4. 저작권
기사 문장을 그대로 옮기지 않는다. 요약은 자기 말로, 인용은 쓰지 않는 것을 기본으로 한다.

## 5. 출력
- 파일명: `ai-news-collage-YYYY-MM-DD.html` (작업 폴더에 저장)
- 답변: 저장 경로, 10건 제목 한 줄 목록, 수집 한계(페이월·날짜 불확실·부족 건수)를 짧게.
- 템플릿: 이 스킬 폴더의 `template.html`을 복사해 `<!-- TILES -->`~`<!-- /TILES -->` 사이에 타일을, `<!-- SOURCES -->` 자리에 출처 `<li>`를 채운다. 헤더의 기준 시각·수집 범위·매체 분포, 푸터의 수집 한계 문구도 매번 실제 값으로 바꾼다.
- 타일 마크업 예시는 `ai-news-collage-2026-12-17.html`(첫 테스트 결과물)을 참고한다.
- 매체 균형: 어느 매체 기사가 0건이면 헤더 분포에 0을 그대로 쓰고 푸터에 이유를 적는다. 관련 없는 기사로 숫자를 맞추지 않는다.
