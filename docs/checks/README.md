# docs/checks — 새 세션 점검 기록

셋업(`install.sh`, `setup/`, 환경 setup script)을 바꿔 머지한 뒤, 새로 만든 컨테이너에서 읽기 전용 점검을 한 번 돌린 기록을 모은다. 이 저장소는 공개이므로 여기에는 계정·세션 식별자, 토큰, 내부 호스트를 가린 사본만 둔다.

- 파일 이름: `<대상>-check-report-<YYYY-MM-DD>.md`
- 점검 전: 환경은 setup script 실행 결과를 저장해 재사용한다. 머지한 변경을 점검하려면 환경 setup script의 버전 주석을 바꾼 뒤 새 세션을 열고, 로그의 `rev=`가 머지 커밋 이후인지 먼저 확인한다.
- 기록 추가 절차:
  1. 점검 세션의 원본 보고를 비공개로 보관한다(소유자에게 첨부 전달).
  2. 가린 사본을 이 폴더에 두고 브랜치 → PR → `lint` 통과 → main 머지.
  3. 아래 표 맨 위에 한 줄 추가(최신순).

| 날짜 | 대상 | 결과 | 관련 변경 | 기록 |
|---|---|---|---|---|
| 2026-12-31 | 법령 조회 `law_lookup` 버전 선택 수정 | PASS (9/9) | [PR #62](https://github.com/ajinnetworks/claude-dotfiles/pull/62), [#64](https://github.com/ajinnetworks/claude-dotfiles/pull/64) | [law-lookup-check-report-2026-12-31.md](law-lookup-check-report-2026-12-31.md) |
| 2026-12-30 | taste-skill 2.6 고정, ECC 규칙 문서 수정, `install-legalize` 준비 | PASS (6/6) | [PR #56](https://github.com/ajinnetworks/claude-dotfiles/pull/56), [#57](https://github.com/ajinnetworks/claude-dotfiles/pull/57), [#60](https://github.com/ajinnetworks/claude-dotfiles/pull/60), [#61](https://github.com/ajinnetworks/claude-dotfiles/pull/61) | [taste-skill-ecc-rules-check-report-2026-12-30.md](taste-skill-ecc-rules-check-report-2026-12-30.md) |
| 2026-12-30 | 에이전트 38개 숨기기 + 플러그인 103개 끄기 (`setup/hide-agents.py`) | PASS (5/5) | [PR #54](https://github.com/ajinnetworks/claude-dotfiles/pull/54) | [hide-agents-check-report-2026-12-30.md](hide-agents-check-report-2026-12-30.md) |
| 2026-12-30 | 중복·미사용 플러그인 96개 끄기 (`setup/disable-plugins.py`) | PASS (4/4) | [PR #47](https://github.com/ajinnetworks/claude-dotfiles/pull/47), [PR #49](https://github.com/ajinnetworks/claude-dotfiles/pull/49), [PR #50](https://github.com/ajinnetworks/claude-dotfiles/pull/50), [PR #52](https://github.com/ajinnetworks/claude-dotfiles/pull/52) | [disable-plugins-check-report-2026-12-30.md](disable-plugins-check-report-2026-12-30.md) |
| 2026-12-24 | 설치 항목 통합 + 짧은 setup script (`START_PARTS`) | PASS (7/7) | [PR #42](https://github.com/ajinnetworks/claude-dotfiles/pull/42) | [consolidated-setup-check-report-2026-12-24.md](consolidated-setup-check-report-2026-12-24.md) |
| 2026-12-16 | CLAUDE.md 디자인 도구 안내 (`install-design-tools`, `command -v astryx`) | PASS (3/3) | [PR #14](https://github.com/ajinnetworks/claude-dotfiles/pull/14), [PR #22](https://github.com/ajinnetworks/claude-dotfiles/pull/22) | [design-tools-guidance-check-report-2026-12-16.md](design-tools-guidance-check-report-2026-12-16.md) |
| 2026-12-12 | music-shorts-factory 스킬 + 나눔 폰트 (`setup/own-skills.sh`) | PASS (6/6) | [PR #17](https://github.com/ajinnetworks/claude-dotfiles/pull/17) | [music-shorts-check-report-2026-12-12.md](music-shorts-check-report-2026-12-12.md) |
| 2026-12-10 | Astryx CLI (`@astryxdesign/cli@latest`) | PASS (5/5) | [PR #7](https://github.com/ajinnetworks/claude-dotfiles/pull/7) | [astryx-check-report-2026-12-10.md](astryx-check-report-2026-12-10.md) |

- 메모 (2026-12-10): [PR #11](https://github.com/ajinnetworks/claude-dotfiles/pull/11) 이후 Astryx CLI는 세션 시작 때 설치되지 않고 `install-design-tools` 명령으로 설치된다. 위 2026-12-10 Astryx 기록은 PR #11 이전 상태다.

## 시험 계획 (아직 실행 전)

- [agent-debate-trigger-check-plan.md](agent-debate-trigger-check-plan.md): `agent-debate`와 `debate`(다중 모델 토론)가 직접 요청할 때만 실행되는지 시험할 문장 28개(agent-debate 16, debate 12). 대상 [PR #28](https://github.com/ajinnetworks/claude-dotfiles/pull/28), [PR #36](https://github.com/ajinnetworks/claude-dotfiles/pull/36), [PR #38](https://github.com/ajinnetworks/claude-dotfiles/pull/38). 실행하면 결과 보고를 위 표에 추가한다.
- [agent-debate-trigger-check-runbook.md](agent-debate-trigger-check-runbook.md): 위 계획을 실제로 돌리기 위한 체크리스트. 사전 설치 확인 명령, 세션 27개 실행 순서(외부 전송·고비용 문장은 뒤로), 붙여 넣을 문장, 결과 기록표.
