# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정 파일.

## WHAT
| 경로 | 설치 위치 | 내용 |
|---|---|---|
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저 작업의 스킬 우선순위 |
| `install.sh` | (실행) | CLAUDE.md 복사 + 디자인 도구 설치: ui-ux-pro-max 스킬 7종(커밋 고정), agent-browser·DESIGN.md·Astryx CLI, Figma Context MCP |

## WHY
- 클라우드 세션 컨테이너는 세션마다 새로 만들어지므로 `~/.claude/` 아래 파일이 사라진다.
- 환경 setup script는 최대 100줄이라 설정 파일 본문을 담을 수 없다.
- 이 저장소에 본문을 두고, setup script는 받아 와서 복사만 한다.

## HOW
환경 setup script의 한 줄이 매 세션 시작 시 실행된다:

```bash
git clone -q --depth 1 https://github.com/ajinnetworks/claude-dotfiles.git /tmp/dotfiles && bash /tmp/dotfiles/install.sh
```

- 수정: 이 저장소를 고쳐 main에 push → 다음 새 세션부터 반영.
- 설치 로그: `/tmp/dotfiles-install.log`. 각 단계는 실패해도 다음 단계를 계속한다.
- 버전 갱신: `install.sh` 상단의 `UUPM_COMMIT`, `NPM_TOOLS`. 새 릴리스를 검토한 뒤에만 올린다.
- 로컬 점검: `bash -n install.sh && shellcheck install.sh`, 필요하면 깨끗한 컨테이너에서 `bash install.sh` 실행.
- CI: PR마다 `.github/workflows/check.yml`의 `lint` 잡이 실행된다(bash -n, ShellCheck, 필수 파일 존재, 비밀정보 패턴 검사). `main`은 PR로만 변경 가능.

## 보안 규칙
- 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다.
- `install.sh`는 매 세션 root 권한으로 실행된다. main에 push할 수 있는 사람은 곧 모든 세션에서 코드를 실행할 수 있다. 협업자 추가·권한 변경에 주의한다.
