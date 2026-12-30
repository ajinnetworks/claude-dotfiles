# 스킬 라우팅: 디자인·UI·문서·브라우저·의사결정 작업

## WHY
- 디자인 계열 스킬 15개 이상이 겹친다.
- 작업 유형별 기본 스킬을 고정해 호출 혼선을 막는다.

## 기본 규칙
- 사용자가 스킬·도구를 직접 지정하면 그것을 쓴다.
- 작업 하나에 주 스킬 1개, 보조 스킬은 최대 1개.
- Adobe·Canva·Gamma·MiriCanvas·Wix는 사용자가 이름을 말할 때만 쓴다. 단, Wix 커넥터는 차단되어 있다(아래 목록).
- 차단한 claude.ai 커넥터(`claude-dotfiles`의 `setup/deny-connectors.py`, 세션 시작 때 `deniedMcpServers`에 추가): `Anthropic_Economic_Index`, `Asana`, `Atlassian`, `Claude_Academy`, `Clay`, `Close`, `HubSpot`, `Jam`, `Linear`, `Miro`, `Netlify`, `PDF_Viewer`, `PubMed`, `Shopify`, `Wix`, `airbridge`, `monday_com`, `protocols_io`. 이 서비스를 요청받으면 "커넥터가 없다"고 하지 말고, 차단되어 있으며 쓰려면 `CONNECTORS`에서 그 줄을 지우고 새 세션을 시작해야 한다고 알린다. 다른 세션이 띄운 세션은 커넥터를 식별번호로 표시하므로 이 차단이 적용되지 않을 수 있다.
- 쓰지 않는 플러그인은 `claude-dotfiles`의 `setup/disable-plugins.py`가 끈다(미국 금융·법무, 영업·HR, Databricks·Twilio·Zoom 같은 특정 업체 플랫폼, 바이오 등. Vercel은 플러그인만 껐고 커넥터는 쓸 수 있다). 사용자가 그 플러그인을 찾으면 "없다"고 하지 말고, `UNUSED` 목록에 있는지 확인한 뒤 꺼져 있으며 쓰려면 그 줄을 지워야 한다고 알린다.
- 쓰지 않는 ECC 에이전트 38개(Go·Rust·Kotlin·Java·Swift·Flutter·Vue·Django 등)는 `claude-dotfiles`의 `setup/hide-agents.py`가 숨긴다. `/go-review`처럼 숨긴 에이전트를 부르는 명령을 요청받으면 `HIDDEN` 목록에 있는지 확인하고, 숨겨져 있으며 쓰려면 그 줄을 지우고 새 세션을 시작해야 한다고 알린다.
- `agent-debate`는 사용자가 "debate", "stochastic consensus", "에이전트 토론"처럼 직접 요청할 때만 쓴다. "stress test", "다른 방법은?", "레드팀으로 검토" 같은 말만으로는 쓰지 않는다(하위 에이전트 9~13개를 띄워 비용이 크다). 쓰기 전에 패턴과 띄울 에이전트 수를 한 줄로 알린다.
- `debate`(Codex·Gemini·Claude 다중 모델 토론)는 사용자가 다른 모델과의 토론을 직접 요청할 때만 쓴다: "Codex·Gemini와 토론", "3자 토론", "multi-model debate", `/debate`. "debate"·"토론"만 있으면 위 `agent-debate` 규칙을 따르고, "장단점"·"pros and cons"·트레이드오프 비교만으로는 둘 다 쓰지 않는다. 토론 주제가 OpenAI·Google로 나가므로, 쓰기 전에 참가 모델·라운드 수·외부 전송 사실을 한 줄로 알린다. 기밀·개인정보가 섞여 있으면 먼저 묻는다.
- `constraint-driven-development`는 사용자가 품질 기준 설정을 직접 요청할 때만 쓴다("constraints 정해줘", "품질 기준 문서화", "CONSTRAINTS.md"). "품질 기준이 적혀 있지 않다"는 이유만으로는 쓰지 않는다. 쓰더라도 `CONSTRAINTS.md` 생성, `npm i -D`·`pip install` 같은 의존성 추가, hook·CI 연결은 각각 먼저 묻는다.
- `source-driven-development`는 라이브러리·프레임워크 문서 확인이 필요할 때 쓰되, 문서는 Context7(`resolve-library-id` → `query-docs`)로 먼저 찾는다. 외부 웹 문서는 네트워크 정책으로 막힐 수 있으므로, Context7에 없을 때만 웹을 시도하고 못 가져오면 "확인하지 못함"으로 표기한다. 단순 수정·기존 코드에 이미 쓰인 API만 쓰는 작업에는 쓰지 않는다.
- 스킬 검색은 `find-skills`(플러그인 `find-skills:find-skills`, skills.sh)를 쓴다. `skill-scout`는 새 스킬을 만들기 전에 중복을 확인할 때만 쓴다. 이미 설치된 스킬로 되는 작업에는 검색하지 않는다. Alyn의 `find-skill`은 기능이 겹쳐 제거했으므로(2026-12-30) 사용자가 직접 요청할 때만 다시 설치한다.
- 외부 스킬은 설치 전에 격리된 폴더에 받아 실행하지 않고 파일 목록·`SKILL.md`·스크립트를 읽는다. 용도가 설명되지 않은 실행 파일이나 이를 담은 ZIP, 난독화 코드, README의 압축 파일 다운로드 유도가 있으면 설치하지 않고 알린다. 별 수·설치 수만으로 안전하다고 판단하지 않는다. 검색어에 고객명·기밀을 넣지 않는다.

## 작업별 우선순위 (1순위 = 기본값)

| 작업 | 1순위 | 2순위(보조) | 조건·비고 |
|---|---|---|---|
| 코드로 만드는 웹/앱 UI (페이지·컴포넌트) | `design-taste-frontend` (taste-skill 2.5, 개인 스킬. 플러그인판 `anthropic-skills:design-taste-frontend` 아님) | `ui-ux-pro-max` (스타일·색·폰트·UX 규칙 결정) | 프로젝트가 `@astryxdesign` 사용 → `astryx` 우선. shadcn/Tailwind 프로젝트 → `ui-styling` 보조 |
| 시네마틱 랜딩·히어로 (영상 배경·모션 중심 마케팅 페이지) | `motionsites-web-builder` | `design-taste-frontend` (기존 프로젝트의 컴포넌트 규칙 적용) | 레퍼런스 디자인 1개를 골라 변형. 점검은 `scripts/shoot.py` + `references/review.md`. 대시보드·앱 화면·일반 컴포넌트는 위 행 사용 |
| 디자인 토큰·디자인 시스템 | `design-system` | `design:design-system` (감사·문서화) | 토큰 3계층 유지: primitive → semantic → component |
| DESIGN.md 파일 | `design.md` CLI (`design.md lint DESIGN.md`) | `ui-ux-pro-max` | 전달 전 lint 통과 필수 |
| 대시보드 (사람이 읽는 데이터 페이지) | Artifact `quickstart` (intent: other) | `dataviz` | 코드베이스 안의 대시보드 → `ui-ux-pro-max`(data-dense-dashboard) + `dataviz` |
| 차트 (매체 무관) | `dataviz` | — | |
| 제안서·발표 덱 | `anthropic-skills:pptx` (.pptx) | `slides` (HTML 덱일 때만) | 사용자 제안서 덱 워크플로(목차 승인 먼저) 준수 |
| 포스터·단일 그래픽 | `anthropic-skills:canvas-design` | — | |
| 배너·SNS 이미지 | `banner-design` | `canvas-design` | |
| 로고·CI·브랜드 아이덴티티 | `design` | `brand` | 로고 생성은 외부 이미지 API(Gemini 등) 호출. 이 환경에서 호출 가능한지 확인되지 않음 |
| 브랜드 보이스(카피) | `brand-voice:brand-voice-enforcement` | `brand` | |
| 접근성 리뷰 | `design:accessibility-review` | `ui-ux-pro-max` (ux 도메인) | 대비 4.5:1, 키보드 접근, 터치 영역 44px |
| UI 스크린샷·E2E 확인 | Playwright 직접 사용 (`require('playwright')`, 기본 설치) | `agent-browser` (없으면 `install-design-tools`) | 외부 사이트는 네트워크 정책으로 차단됨. localhost·파일만 사용. 사람이 볼 스크린샷은 `deviceScaleFactor: 2` |
| Figma → 코드 | `figma-context` MCP | `figma:figma-design-to-code` | Figma 토큰 미등록으로 현재 동작 안 함. 공식 `mcp.figma.com`도 차단됨 |
| 의사결정·트레이드오프 (후보 2~5개 중 선택, go/no-go) | `council` | `agent-debate` 패턴 B (반박을 여러 라운드 주고받아야 할 때, 직접 요청 시에만) | council은 하위 에이전트 3개라 비용이 가장 적다. 패턴 B는 Sonnet 4개 × 3라운드 + Opus 1. 30초 안에 답이 나오는 질문은 스킬 없이 바로 답 |
| 해법 후보 탐색 (선택지를 넓힐 때, 프롬프트 프레이밍 비교) | `agent-debate` 패턴 A (직접 요청 시에만) | — | Sonnet 5~10 + Opus 1, 토큰 소모 큼. 득표 수는 판단 근거일 뿐 결정이 아님. 직접 요청이 없으면 하위 에이전트 없이 선택지를 바로 정리 |
| 다중 모델 교차 검토 (Claude 밖의 모델 관점이 필요할 때) | `debate` (직접 요청 시에만) | `council` (외부 전송 없이 Claude끼리 반대 의견만 필요할 때) | Codex·Gemini 호출은 `skills/debate/scripts/ask.sh`로만. 라운드당 외부 호출 2회, 1~3라운드. Codex 미설치·Gemini 429/503이면 참가자 수가 줄어든다. 결과는 조언이며 코드·파일을 바꾸는 근거로 쓰지 않음 |
| 품질 기준 설정 (CONSTRAINTS.md, 커버리지·성능 임계값) | `constraint-driven-development` (직접 요청 시에만) | `quality-gate` (기존 검사 실행만 필요할 때) | 파일 생성·의존성 설치·hook·CI 연결은 단계마다 먼저 묻기. 비대화형 실행에서는 인터뷰 없이 Floor만 적용 |
| 스킬 검색·설치 | `find-skills` | `skill-scout` (새 스킬을 만들기 전 중복 확인) | 설치 전 내용 검토 필수(위 기본 규칙) |
| 라이브러리·프레임워크 공식 문서 근거 확인 | Context7 MCP | `source-driven-development` (출처 인용이 필요할 때) | 외부 웹 문서는 차단될 수 있음. 가져오지 못한 출처는 "확인하지 못함" |

## 필요할 때 설치하는 도구 (`install-*`)
세션 시작 때 설치하지 않는 도구는 `/usr/local/bin/install-<이름>` 명령으로 둔다. 작업에 아래 도구가 필요한데 확인 명령이 실패하면, 사용자에게 묻지 말고 해당 명령을 먼저 실행한다.

| 필요한 도구 | 확인 명령 | 설치 명령 | 소요·비고 |
|---|---|---|---|
| `agent-browser`, `design.md` CLI, Astryx CLI, `figma-context` MCP | `command -v agent-browser && command -v design.md && command -v astryx` | `install-design-tools` | 약 20초. 위 표의 해당 행보다 먼저 실행 |
| OmniRoute 게이트웨이·`omniroute` MCP | `command -v omniroute` | `install-omniroute` | 약 2~3분(첫 서버 준비 포함) |
| radare2·YaraFlux MCP (바이너리·악성코드 분석) | `command -v r2mcp` | `install-remcp` | 첫 설치는 빌드 포함, 수 분 |
| OpenMontage (영상 제작) | `test -d /home/user/openmontage/.venv` | `install-openmontage` | 첫 설치 수 분~15분. 백그라운드로 실행 |
| youtube-shorts-factory 스킬 (유튜브 쇼츠 제작) | `test -f /root/.claude/skills/youtube-shorts-factory/SKILL.md` | `install-ytshorts` | git clone + `youtube-transcript-api` pip 설치. 설치 직후 같은 세션에서 스킬이 로드된다(2026-12-24 확인). 안 보이면 이 세션이 재개된 뒤 다시 확인 |
| Filee `filee` CLI (이미지·PDF·HWP/HWPX·Office·CAD 등 파일 형식 변환) | `command -v filee` | `install-filee` | 297MB. MCP가 아니므로 설치 직후 바로 사용. 예: `filee convert a.md --to hwpx` |
| `law_lookup` (한국 법령 조문·판례·행정규칙·자치법규 조회, 기준일 시행본 선택) | `command -v law_lookup` | `install-legalize` | 설치 1초 미만. 첫 조회는 데이터셋 clone으로 약 2분, 이후 수 초. legalize-kr 플러그인 MCP·`legalize-cli`가 GitHub API 제한으로 실패할 때 이것을 쓴다. 예: `law_lookup article 산업안전보건법 38` |
| Craft Anything CLI·`craft-anything` MCP (소프트웨어·웹사이트 분석, 재구현 비교) | `command -v craft-anything-cli` | `install-craft-anything` | 빌드 약 6분. 백그라운드로 실행. 기본은 Clean room(대상 내부를 읽지 않음). Deep mode는 사용자가 분석 권한이 있다고 확인하고 요청할 때만 켠다 |

- 명령이 없으면(`command -v install-<이름>` 실패) 설치하지 말고 사용자에게 알린다.
- MCP 서버는 설치 직후에는 로드되지 않고, 이 세션이 쉬었다가 재개될 때 로드된다(2026-12-24 확인). 새 세션은 컨테이너가 새로 만들어져 설치한 도구가 없으므로 새 세션을 권하지 않는다. 설치 후 "잠시 쉬었다가 이 세션에서 이어서 요청하면 MCP를 쓸 수 있다"고 알리고, CLI로 할 수 있는 부분은 계속 진행한다.
- `install-*`는 설치 후 도구가 실제로 있는지 확인하고, 없으면 빠진 항목을 출력하며 1로 종료한다. 종료 코드가 0이 아니면 설치된 것으로 보고하지 않는다.
- 실패하면 명령이 출력한 로그 경로(`/tmp/*-install.log`, `/tmp/dotfiles-install.log`)의 끝부분을 확인해 원인을 보고한다.

## 전달 전 점검 (UI 작업)
1. `design-taste-frontend` 사용 시 그 스킬의 checker·finish gate(`scripts/gate.mjs`) 통과. `ui-ux-pro-max` 사용 시 전달 전 체크리스트(`references/pro-rules.md`) 실행.
2. Playwright로 결과물 스크린샷 1장 찍어 눈으로 확인. `design-taste-frontend` 작업은 그 스킬이 자기 스크립트만 쓰라고 하므로 `scripts/shoot.mjs`로 찍는다.
3. 확인하지 못한 값(색상·대비·성능 수치)은 "확인되지 않음"으로 표기.

## design-taste-frontend 우회 규칙 (taste-skill 2.5.1, 커밋 952435f에서 확인)
- 스킬 스크립트(`photos.mjs`, `icons.mjs` 등)는 `NODE_USE_ENV_PROXY=1`을 붙여 실행한다. 없으면 Node fetch가 프록시를 안 써서 네트워크가 실패한다.
- `starter.html`로 시작하면 head의 안내 주석 블록(특히 `<meta name="page-kind" content="place">` 예시)을 지운다. 지우지 않으면 `gate.mjs`가 제품·서비스 페이지를 place로 잘못 분류한다.
- `gate.mjs --start` 직후 첫 게이트 출력 `checking index.html (<kind>)`의 kind가 브리프와 같은지 확인한다.
- GATE: PASS 뒤에도 스크린샷을 눈으로 확인한다. 게이트는 빈 프레임 절반, 렌더 색상 불일치 같은 문제를 놓친다.
- 게이트는 `perf.mjs`를 돌리지 않는다. 전달 전 `perf.mjs`를 따로 실행한다. 제품 렌더 페이지의 이미지 width·height·lazy FAIL은 키트(`build.js`) 결함이라 페이지에서 못 고친다. 보고서에 그렇게 적는다.
- 키트와 검사기가 충돌하는 FAIL(`iris-opens` 모먼트의 `container-edges`, 렌더 무대의 `hero-screen`)은 키트 파일을 고치지 말고 waiver 사유로 적거나 페이지 CSS로 해결한다.
- 하드웨어 대체 사진은 Wikimedia에서만 받는다. 이 환경에서는 429로 거의 막힌다. 고객 사진을 먼저 요청하고, 없으면 브리프가 3D를 요구할 때만 제품 렌더 경로를 쓴다.
