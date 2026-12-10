# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정과 설치 스크립트.

## WHAT
| 경로 | 설치 위치 / 역할 | 내용 |
|---|---|---|
| `install.sh` | 진입점 (setup script가 실행) | CLAUDE.md 복사 후 `setup/*.sh`를 순서대로 실행. `ONDEMAND_PARTS`(현재 omniroute)는 시작 때 실행하지 않고 `install-<part>` 명령만 만든다 |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저 작업의 스킬 우선순위 |
| `setup/plugins.sh` | — | 플러그인: anthropics/skills 3종, legalize-kr(+MCP 차단), Codex 플러그인·CLI |
| `setup/codex-default-model.py` | `~/.codex/config.toml` | 기본 모델을 TOML 루트에 설정(없을 때만, 기존 표 보존) |
| `setup/deny-legalize-mcp.py` | `~/.claude/settings.json` | legalize-kr 번들 MCP 서버를 `deniedMcpServers`에 등록 |
| `setup/omniroute.sh` | — | OmniRoute 게이트웨이 설치 + `omniroute` MCP 등록. 필요할 때 `install-omniroute`로 실행(세션 시작 때는 실행 안 함) |
| `omniroute/seed.json`, `seed.mjs` | `/usr/local/share/omniroute/` | 프로바이더·콤보 시드 |
| `omniroute/omniroute-mcp.sh` | `/usr/local/bin/omniroute-mcp` | MCP stdio 래퍼 |
| `setup/extra-skills.sh` | `~/.claude/skills/` | 서드파티 프롬프트 전용 스킬. claude-illegal-codes 5종(china-maxing, aura-farming, 67, crash-out, larp), 커밋 고정 |
| `setup/design-tools.sh` | `~/.claude/skills/` 등 | ui-ux-pro-max 스킬 7종(커밋 고정), agent-browser·DESIGN.md·Astryx CLI, Figma Context MCP |

## WHY
- 클라우드 세션 컨테이너는 세션마다 새로 만들어지므로 `~/.claude/` 아래 파일이 사라진다.
- 환경 setup script는 최대 100줄이고 PR 검토·CI를 거치지 않는다.
- 설치 로직을 이 저장소로 옮겨 PR + `lint` 필수 검사를 거치게 한다.

## HOW
클라우드 환경(Default)의 setup script 전문. 새 컨테이너가 만들어질 때마다 root로 실행된다:

```bash
#!/bin/bash
# claude-dotfiles: clone (3 tries, 5s apart, 120s timeout each), then run install.sh; never blocks session start
D=/tmp/dotfiles; R=https://github.com/ajinnetworks/claude-dotfiles.git
for i in 1 2 3; do rm -rf $D; timeout 120 git clone -q --depth 1 $R $D && break; echo "dotfiles clone try $i failed" >>/tmp/dotfiles-install.log; sleep 5; done
[ -f $D/install.sh ] && bash $D/install.sh; rm -rf $D
exit 0
```

- 받아 오기: 최대 3회 시도(간격 5초, 1회 최대 120초). 실패할 때마다 로그에 `dotfiles clone try N failed`를 남긴다. 3회 모두 실패하면 설치를 건너뛰고 세션은 정상 시작된다. 이때 플러그인·OmniRoute·Codex·디자인 도구가 모두 빠진다.
- setup script 자체는 이 저장소 밖(클라우드 환경 설정)에 있어 PR·CI를 거치지 않는다. 위 전문은 참고용 사본이며, 바꿀 때는 양쪽을 함께 고친다.
- 수정: 브랜치 → PR → `lint` 통과 → main 머지 → 다음 새 세션부터 반영. main 직접 push는 막혀 있다.
- 실행 주체 판별: 로그의 `start` 줄에 `boot=`(컨테이너 부팅 시각)과 `since_boot=`(부팅 후 경과 초)가 남는다. setup script 실행이면 보통 부팅 직후(수 분 이내), 세션 중 수동 재실행이면 그보다 크다. 끝 줄의 `took=`는 소요 시간. 판별을 위해 로그를 지우지 말 것(append 전용).
- 필요할 때만 설치하는 부분: `install.sh`의 `ONDEMAND_PARTS`. 세션 시작 때 실행하지 않고, 저장소 사본을 `/usr/local/share/claude-dotfiles`에 남긴 뒤 `/usr/local/bin/install-<part>` 명령을 만든다. OmniRoute를 여기로 옮긴 이유: npm 설치에 깨끗한 컨테이너 기준 약 70초가 들고, 첫 MCP 기동(비밀번호 설정·키 발급·재시작 2회)이 Claude의 MCP 연결 제한 30초를 넘겨 매 세션 연결에 실패했다. 실행 후 새 세션을 시작해야 `omniroute` MCP가 로드된다.
- 설치 로그: `/tmp/dotfiles-install.log`. 각 부분은 실패해도 다음 부분을 계속한다. 줄 머리의 `[plugins]`·`[omniroute]`·`[design-tools]`로 구분.
- 버전 갱신: `setup/design-tools.sh`의 `UUPM_COMMIT`·`NPM_TOOLS`, `setup/omniroute.sh`의 `OMNIROUTE_VERSION`, `setup/extra-skills.sh`의 `ICODES_COMMIT`. 새 릴리스를 검토한 뒤에만 올린다. 예외: Astryx CLI(`@astryxdesign/cli@latest`)는 의도적으로 최신판을 따른다.
- 로컬 점검: `bash -n` + `shellcheck` (모든 `*.sh`), 필요하면 깨끗한 컨테이너에서 `bash install.sh` 실행.
- CI: PR마다 `.github/workflows/check.yml`의 `lint` 잡 실행(bash -n, ShellCheck, 필수 파일·실행 권한, Python·JSON·JS 문법, `tests/` 단위 테스트, 비밀정보 패턴).
- 단위 테스트: `python3 -m unittest discover -s tests -v`

## 보안 규칙
- 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다. 실제 키는 클라우드 환경의 네트워크 프록시가 주입한다.
- `install.sh`는 매 세션 root 권한으로 실행된다. main에 머지할 수 있는 사람은 곧 모든 세션에서 코드를 실행할 수 있다. 협업자 추가·권한 변경에 주의한다.
