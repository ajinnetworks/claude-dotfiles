# 점검 보고: taste-skill 2.6 고정, ECC 규칙 문서 수정, install-legalize — 2026-12-30

> 공개용 가린 사본이다. 세션 식별자는 [redacted]로 바꿨다.

## 대상
main `50a2590`. 앞선 점검([hide-agents-check-report-2026-12-30.md](hide-agents-check-report-2026-12-30.md), `1b9544d`) 뒤에 머지된 것:
- [PR #56](https://github.com/ajinnetworks/claude-dotfiles/pull/56): ECC 규칙 문서의 에이전트 이름 수정 (`setup/fix-ecc-rules.py`)
- [PR #57](https://github.com/ajinnetworks/claude-dotfiles/pull/57), [PR #60](https://github.com/ajinnetworks/claude-dotfiles/pull/60): 법령 조회 `install-legalize`
- [PR #59](https://github.com/ajinnetworks/claude-dotfiles/pull/59), [PR #61](https://github.com/ajinnetworks/claude-dotfiles/pull/61): taste-skill 규칙. #59의 2.5.1 규칙을 #61이 2.6 기준으로 바꾸고 커밋을 고정했다

## 방법
- Default 환경 setup script의 버전 주석을 `50a2590`으로 바꿔 저장된 설치 결과를 새로 만들게 했다.
- 새로 만든 세션 [redacted] (Haiku, Bash 1회, 임시 폴더에 시험 페이지 1개만 생성). 판정은 점검을 맡긴 세션이 명령 출력 원문을 읽고 했다.

## 결과: PASS (6/6)

| 항목 | 결과 | 확인한 값 |
|---|---|---|
| 1. 설치 로그 | PASS | `rev=50a2590`, `took=34s`. `START_PARTS` 6개, `deny-connectors`, `disable-plugins`, `hide-agents`, `fix-ecc-rules` 모두 ok. 실패·재시도 줄 없음 |
| 2. 플러그인·에이전트 | PASS | 플러그인 103개 꺼짐, 목록에 있는데 켜져 있는 것 0개. 켜져 있어야 하는 5개 모두 켜짐. `Agent(...)` 거부 규칙 38개 |
| 3. ECC 규칙 문서 | PASS | `common/`에 `ecc:` 0개, `rust-reviewer`·`go-reviewer`·`harmonyos` 언급 0개, `README.md` 없음, 합계 18,060바이트 (수정 전 `README.md` 포함 24,071바이트) |
| 4. taste-skill | PASS | HEAD `bada7b7`, `SKILL.md` 2.6, `CLAUDE.md`의 버전 표기 2곳 모두 2.6 |
| 5. `look.mjs` | PASS | 시험 페이지를 5개 폭에서 촬영하고 `report.json` 생성. 지적 1건(세리프 글꼴)은 글꼴을 정하지 않은 시험 페이지라 예상한 결과 |
| 6. `install-legalize` | PASS | 명령과 `law_lookup.py`가 있고 `CLAUDE.md`에 안내가 있음 |

## 첫 요청 입력 토큰
258,240 (앞선 점검 258,688). 각 1회 측정이고 점검 요청문의 길이가 달라, 이 차이는 절감으로 보지 않는다.

## 확인하지 않은 것
- `install-legalize`의 실제 설치와 법령 조회
- taste-skill 2.6으로 실제 페이지 제작, 2.5 키트와 검사기의 충돌이 2.6에도 남아 있는지
- 사람이 직접 연 세션의 토큰
- Default 외의 환경
- 비용: 약 $0.29 (정가 기준)
