# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정과 설치 스크립트.

## WHAT
| 경로 | 설치 위치 / 역할 | 내용 |
|---|---|---|
| `install.sh` | 진입점 (setup script가 실행) | CLAUDE.md 복사 후 `setup/*.sh`를 순서대로 실행 |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저 작업의 스킬 우선순위 |
| `setup/plugins.sh` | — | 플러그인: anthropics/skills 3종, legalize-kr(+MCP 차단), Codex 플러그인·CLI |
| `setup/codex-default-model.py` | `~/.codex/config.toml` | 기본 모델을 TOML 루트에 설정(없을 때만, 기존 표 보존) |
| `setup/deny-legalize-mcp.py` | `~/.claude/settings.json` | legalize-kr 번들 MCP 서버를 `deniedMcpServers`에 등록 |
| `setup/omniroute.sh` | — | OmniRoute 게이트웨이 설치 + `omniroute` MCP 등록 |
| `omniroute/seed.json`, `seed.mjs` | `/usr/local/share/omniroute/` | 프로바이더·콤보 시드 |
| `omniroute/omniroute-mcp.sh` | `/usr/local/bin/omniroute-mcp` | MCP stdio 래퍼 |
| `setup/design-tools.sh` | `~/.claude/skills/` 등 | ui-ux-pro-max 스킬 7종(커밋 고정), agent-browser·DESIGN.md·Astryx CLI, Figma Context MCP |

## WHY
- 클라우드 세션 컨테이너는 세션마다 새로 만들어지므로 `~/.claude/` 아래 파일이 사라진다.
- 환경 setup script는 최대 100줄이고 PR 검토·CI를 거치지 않는다.
- 설치 로직을 이 저장소로 옮겨 PR + `lint` 필수 검사를 거치게 한다.

## HOW
환경 setup script가 매 세션 시작 시 실행한다:

```bash
git clone -q --depth 1 https://github.com/ajinnetworks/claude-dotfiles.git /tmp/dotfiles && bash /tmp/dotfiles/install.sh
```

- 수정: 브랜치 → PR → `lint` 통과 → main 머지 → 다음 새 세션부터 반영. main 직접 push는 막혀 있다.
- 설치 로그: `/tmp/dotfiles-install.log`. 각 부분은 실패해도 다음 부분을 계속한다. 줄 머리의 `[plugins]`·`[omniroute]`·`[design-tools]`로 구분.
- 버전 갱신: `setup/design-tools.sh`의 `UUPM_COMMIT`·`NPM_TOOLS`, `setup/omniroute.sh`의 `OMNIROUTE_VERSION`. 새 릴리스를 검토한 뒤에만 올린다.
- 로컬 점검: `bash -n` + `shellcheck` (모든 `*.sh`), 필요하면 깨끗한 컨테이너에서 `bash install.sh` 실행.
- CI: PR마다 `.github/workflows/check.yml`의 `lint` 잡 실행(bash -n, ShellCheck, 필수 파일·실행 권한, Python·JSON·JS 문법, `tests/` 단위 테스트, 비밀정보 패턴).
- 단위 테스트: `python3 -m unittest discover -s tests -v`

## 보안 규칙
- 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다. 실제 키는 클라우드 환경의 네트워크 프록시가 주입한다.
- `install.sh`는 매 세션 root 권한으로 실행된다. main에 머지할 수 있는 사람은 곧 모든 세션에서 코드를 실행할 수 있다. 협업자 추가·권한 변경에 주의한다.
