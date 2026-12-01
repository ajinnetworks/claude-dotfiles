# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정 파일.

## WHAT
| 경로 | 설치 위치 | 내용 |
|---|---|---|
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저 작업의 스킬 우선순위 |

## WHY
- 클라우드 세션 컨테이너는 세션마다 새로 만들어지므로 `~/.claude/` 아래 파일이 사라진다.
- 환경 setup script는 최대 100줄이라 설정 파일 본문을 담을 수 없다.
- 이 저장소에 본문을 두고, setup script는 받아 와서 복사만 한다.

## HOW
환경 setup script의 한 줄이 매 세션 시작 시 실행된다:

```bash
git clone -q --depth 1 https://github.com/ajinnetworks/claude-dotfiles.git /tmp/dotfiles && cp /tmp/dotfiles/claude/CLAUDE.md ~/.claude/CLAUDE.md
```

- 수정: 이 저장소의 `claude/CLAUDE.md`를 고쳐 main에 push → 다음 새 세션부터 반영.
- 이 저장소는 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다.
