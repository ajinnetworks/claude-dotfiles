# 점검 보고: 중복·미사용 플러그인 끄기 (PR #47, #49, #50, #52) — 2026-12-30

> 공개용 가린 사본이다. 세션 식별자는 [redacted]로 바꿨다.

## 대상
- `setup/disable-plugins.py`: 세션 시작 때 claude.ai 동기화 플러그인을 `enabledPlugins`에서 끈다
  - [PR #47](https://github.com/ajinnetworks/claude-dotfiles/pull/47): 중복 플러그인 20개
  - [PR #49](https://github.com/ajinnetworks/claude-dotfiles/pull/49): 대체 플러그인을 확인할 수 없는 2개를 제외해 18개로 변경
  - [PR #50](https://github.com/ajinnetworks/claude-dotfiles/pull/50): 쓰지 않는 플러그인 77개 추가
  - [PR #52](https://github.com/ajinnetworks/claude-dotfiles/pull/52): `vercel` 추가 (모두 96개)

## 방법
- Default 환경에 새로 만든 세션 3개 [redacted] (Haiku, 읽기 전용)
- 판정은 점검을 맡긴 세션이 명령 출력 원문을 읽고 했다.

## 결과: PASS (4/4, 3차 점검)

| 점검 | 설치된 커밋 | 꺼진 플러그인 | 첫 요청 입력 토큰 | 결과 |
|---|---|---|---|---|
| 1차 (PR #47 머지 직후) | `0f20005` (머지 전) | 0개 | 294,409 | FAIL: 저장된 설치 결과를 재사용 |
| 2차 (setup script의 버전 주석 변경 후) | `1e10b57` (PR #47) | 20개 | 293,345 | PASS |
| 3차 (PR #50, #52 머지 후) | `1f4b41a` (PR #52) | 96개 | 268,118 | PASS |

3차 점검의 세부 항목:

| 항목 | 결과 | 확인한 값 |
|---|---|---|
| 1. 설치 로그 | PASS | `START_PARTS` 6개, `deny-connectors`, `disable-plugins` 모두 ok. `took=31s`. 실패·재시도 줄 없음 |
| 2. 꺼진 플러그인 | PASS | `disabled plugins: 96 added` (중복 18 + 미사용 78). 목록에 있는데 켜져 있는 것 0개 |
| 3. 계정에 없는 이름 | PASS | 0개 |
| 4. 켜져 있어야 하는 플러그인 | PASS | `slack-by-salesforce`, `claude-for-manufacturing`, `contract-review`, `jurisupport`, `egm` 모두 켜짐 |

## 알게 된 점
- **머지만으로는 새 세션에 적용되지 않는다.** 환경은 setup script의 실행 결과를 저장해 두고 재사용한다. 1차 점검의 세션 시작 기록에 `Setup script cached from previous run`이 남았다. setup script의 버전 주석을 바꾸자 다음 세션에서 새로 실행됐다.
- 시작 토큰은 2차에서 3차 사이에 25,227(8.6%) 줄었다. 각 1회 측정이고, 그 사이 머지된 다른 변경의 영향은 나누지 않았다.

## 확인하지 않은 것
- 사람이 직접 연 세션의 토큰. 점검 세션은 다른 세션이 띄운 것이라 커넥터 차단([PR #43](https://github.com/ajinnetworks/claude-dotfiles/pull/43))이 적용되지 않았을 수 있다.
- Default 외의 환경.
- 비용: 약 $0.39 + $0.24 + $0.21 (정가 기준).
