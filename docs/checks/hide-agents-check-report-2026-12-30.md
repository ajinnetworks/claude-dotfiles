# 점검 보고: 에이전트 38개 숨기기, 플러그인 7개 추가로 끄기 (PR #54) — 2026-12-30

> 공개용 가린 사본이다. 세션 식별자는 [redacted]로 바꿨다.

## 대상
- [PR #54](https://github.com/ajinnetworks/claude-dotfiles/pull/54): `setup/hide-agents.py` 추가(ECC 에이전트 38개를 `permissions.deny`로 숨김), `setup/disable-plugins.py`에 플러그인 7개 추가(모두 103개)
- 앞선 점검: [disable-plugins-check-report-2026-12-30.md](disable-plugins-check-report-2026-12-30.md) (플러그인 96개까지)

## 방법
- Default 환경 setup script의 버전 주석을 `1b9544d`로 바꿔 저장된 설치 결과를 새로 만들게 했다.
- 새로 만든 세션 [redacted] (Haiku, 읽기 전용, Bash 1회). 판정은 점검을 맡긴 세션이 명령 출력 원문을 읽고 했다.

## 결과: PASS (5/5)

| 항목 | 결과 | 확인한 값 |
|---|---|---|
| 1. 설치 로그 | PASS | `rev=1b9544d`, `took=29s`. `START_PARTS` 6개, `deny-connectors`, `disable-plugins`, `hide-agents` 모두 ok. 실패·재시도 줄 없음 |
| 2. 꺼진 플러그인 | PASS | `disabled plugins: 103 added`. 목록에 있는데 켜져 있는 것 0개, 계정에 없는 이름 0개 |
| 3. 켜져 있어야 하는 플러그인 | PASS | `slack-by-salesforce`, `claude-for-manufacturing`, `contract-review`, `jurisupport`, `egm` 모두 켜짐 |
| 4. 숨긴 에이전트 | PASS | `Agent(...)` 거부 규칙 38개. 에이전트 파일이 없는 이름 0개 |
| 5. 보여야 하는 에이전트 | PASS | `/review-pr`이 부르는 5개와 Python·C++·C#·TypeScript·React·일반·보안 리뷰 에이전트가 거부 규칙에 없음 |

## 첫 요청 입력 토큰

| 시점 | 토큰 | 직전 대비 |
|---|---|---|
| 끄기 전 | 294,409 | |
| 플러그인 20개 끔 | 293,345 | -0.4% |
| 플러그인 96개 끔 | 268,118 | -8.6% |
| 플러그인 103개 끔, 에이전트 38개 숨김 | 258,688 | -3.5% |

처음보다 35,721(12%) 줄었다. 각 1회 측정이고, 그 사이 머지된 다른 변경의 영향은 나누지 않았다.

## 확인하지 않은 것
- 다음 명령은 파일에 숨긴 에이전트 이름이 적혀 있어 제대로 동작하지 않을 수 있다. 실행해 보지는 않았다: `/go-build`, `/go-review`, `/rust-build`, `/rust-review`, `/kotlin-build`, `/kotlin-review`, `/flutter-build`, `/flutter-review`, `/flutter-test`, `/vue-review`, `/gan-build`, `/hookify`, `/marketing-campaign`
- 사람이 직접 연 세션의 토큰. 점검 세션은 다른 세션이 띄운 것이라 커넥터 차단([PR #43](https://github.com/ajinnetworks/claude-dotfiles/pull/43))이 적용되지 않았을 수 있다.
- Default 외의 환경.
- 비용: 약 $0.21 (정가 기준).
