# 점검 보고: CLAUDE.md 디자인 도구 안내 (PR #14, #22) — 2026-12-16

> 공개용 가린 사본이다. 세션 식별자는 [redacted]로 바꿨고, 원본 보고는 소유자에게 전달했다.

## 대상
- [PR #14](https://github.com/ajinnetworks/claude-dotfiles/pull/14): `claude/CLAUDE.md`에 `install-*` 명령 안내 표 추가
- [PR #22](https://github.com/ajinnetworks/claude-dotfiles/pull/22): 디자인 도구 확인 명령에 `command -v astryx` 추가 (머지 커밋 `72700db`)

## 방법
- 새로 만든 세션 [redacted] (Haiku, 읽기 전용, Bash 1회)
- 이 세션은 미리 만들어 둔 대기 컨테이너를 썼다(`warm_spare_claimed: true`). 그래서 설치 로그의 `rev=`를 머지 커밋과 먼저 대조했다.

## 결과: PASS (3/3)

| 항목 | 결과 | 확인한 값 |
|---|---|---|
| A. 설치된 dotfiles 커밋 | PASS | `/tmp/dotfiles-install.log`의 `rev=72700db` (PR #22 머지 커밋, 이후 커밋 없음) |
| B. PR #14 | PASS | `~/.claude/CLAUDE.md` 28행, 36행에 `install-design-tools` 안내 있음 |
| C. PR #22 | PASS | `~/.claude/CLAUDE.md` 36행 확인 명령에 `command -v astryx` 포함 |

- B와 C는 문자열이 있는지로 판정했다. 36행 내용이 main과 같은지는 점검을 맡긴 세션이 main에서 따로 확인했다.
- 비용: 약 $0.32.

## 앞선 점검과의 관계
2026-12-10 점검(같은 대상의 PR #11~#14)에서는 설치된 커밋이 `0988ab8`(PR #13 머지)이라 PR #14 항목이 FAIL이었다. 대기 컨테이너의 셋업이 PR #14 머지보다 먼저 실행됐기 때문이다. 이번 결과로 그 실패가 dotfiles 문제가 아니라 설치 시점 차이였음이 확인됐다.
