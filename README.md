# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정과 설치 스크립트.

## WHAT
| 경로 | 설치 위치 / 역할 | 내용 |
|---|---|---|
| `install.sh` | 진입점 (setup script가 실행) | CLAUDE.md 복사 후 `setup/*.sh`(plugins → design-skills → extra-skills → own-skills)를 순서대로 실행. `ONDEMAND_PARTS`(현재 omniroute, design-tools, openmontage, remcp, ytshorts, filee)는 시작 때 실행하지 않고 `install-<part>` 명령만 만든다 |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저·의사결정 작업의 스킬 우선순위 |
| `setup/plugins.sh` | — | 플러그인: anthropics/skills 3종, legalize-kr(+MCP 차단), Codex 플러그인·CLI |
| `setup/codex-default-model.py` | `~/.codex/config.toml` | 기본 모델을 TOML 루트에 설정(없을 때만, 기존 표 보존) |
| `setup/deny-legalize-mcp.py` | `~/.claude/settings.json` | legalize-kr 번들 MCP 서버를 `deniedMcpServers`에 등록 |
| `setup/deny-connectors.py` | `~/.claude/settings.json` | 쓰지 않는 claude.ai 커넥터 18개를 이름으로 `deniedMcpServers`에 등록해 시작 토큰을 줄인다. 계정 설정은 그대로. 다시 쓰려면 목록에서 해당 줄을 지운다. 다른 세션이 띄운 세션은 커넥터를 식별번호로 표시하므로 적용되지 않는다 |
| `setup/omniroute.sh` | — | OmniRoute 게이트웨이 설치 + `omniroute` MCP 등록. 필요할 때 `install-omniroute`로 실행(세션 시작 때는 실행 안 함) |
| `omniroute/seed.json`, `seed.mjs` | `/usr/local/share/omniroute/` | 프로바이더·콤보 시드 |
| `omniroute/omniroute-mcp.sh` | `/usr/local/bin/omniroute-mcp` | MCP stdio 래퍼. 순위표 동기화(`api.wulong.dev`, Hugging Face)는 끔. `--provision`은 첫 준비만 하고 종료(`setup/omniroute.sh`가 호출). 그 뒤에는 게이트웨이를 백그라운드로 띄우고 MCP가 먼저 응답한다 |
| `setup/extra-skills.sh` | `~/.claude/skills/` | 서드파티 프롬프트 중심 스킬(실행 파일은 constraint-driven-development의 `quality-gate.mjs` 하나). claude-illegal-codes 5종(china-maxing, aura-farming, 67, crash-out, larp), agent-debate(다중 에이전트 토론, SKILL.md·LICENSE만), addyosmani/agent-skills 4종(constraint-driven-development, source-driven-development, observability-and-instrumentation, deprecation-and-migration), 커밋 고정 |
| `setup/own-skills.sh` | `~/.claude/skills/`, `~/.agents/skills/` | 이 저장소의 `skills/*/` 를 복사(SKILL.md 있는 폴더만). `yt-*`는 Codex용 경로에도 복사. music-shorts-factory용 한글 폰트(fonts-nanum)가 없으면 apt로 설치(약 3초) |
| `skills/music-shorts-factory/` | `~/.claude/skills/music-shorts-factory/` | 자체 보유 곡으로 60초 음악감상 쇼츠 제작 스킬. youtube-shorts-factory를 음악용으로 고친 버전. `scripts/assemble.sh`(ffmpeg 조립)는 세션 시작 때 실행되지 않는다 |
| `skills/yt-*/` (11종) | `~/.claude/skills/`, `~/.agents/skills/`(Codex) | 유튜브 운영 스킬. [youtube-agent-skill](https://github.com/jakeschincariol/youtube-agent-skill)(MIT) 커밋 a2feb21을 복사해 한국어 지원을 추가한 버전. 한국어 규칙은 `skills/yt-script/korean.py`와 `hooks.json`의 `match_ko`. 도구끼리 서로 import하므로 11개를 함께 둔다. 한국어 점수는 실제 영상으로 보정하지 않았다 |
| `skills/debate/` | `~/.claude/skills/debate/` | Codex·Gemini·Claude 라운드 토론 스킬. [claude-debate-skill](https://github.com/ai-younggle-man/claude-debate-skill) 커밋 f673079의 토론 흐름을 쓰고, 모델 호출은 `scripts/ask.sh`로 바꿨다: 프롬프트는 파일로만 넘겨 셸 확장 없음, Codex는 read-only 샌드박스(`--full-auto` 제거), Gemini는 CLI 대신 OpenAI 호환 엔드포인트(프록시 키가 이쪽에서만 통함)와 429/503 시 모델 폴백. 테스트 `tests/test_debate_ask.py` |
| `setup/design-skills.sh` | `~/.claude/skills/` | ui-ux-pro-max 스킬 7종(커밋 고정). 세션 시작 때 실행(약 1초) |
| `setup/design-tools.sh` | npm 전역, `~/.claude/skills/` 등 | agent-browser·DESIGN.md·Astryx CLI(+ agent-browser·Astryx 스킬), Figma Context MCP. 필요할 때 `install-design-tools`로 실행(npm 약 20초, 세션 시작 때는 실행 안 함) |
| `setup/openmontage.sh` | `/home/user/openmontage` | OpenMontage(영상 제작): make setup, 개발 의존성, Piper 음성, Remotion이 기본 설치 Chrome을 쓰도록 연결. 필요할 때 `install-openmontage`로 실행(첫 설치 수 분~15분) |
| `setup/remcp.sh` | `/opt/mcp`, `/usr/local` | radare2 6.2.6 + r2mcp 1.9.0 + YaraFlux(커밋 1c4769d) 빌드·설치, `radare2`·`yaraflux` MCP 등록. 필요할 때 `install-remcp`로 실행(첫 설치는 빌드 포함 수 분) |
| `setup/ytshorts.sh` | `~/.claude/skills/youtube-shorts-factory` | youtube-shorts-factory 스킬 + `youtube-transcript-api`. 필요할 때 `install-ytshorts`로 실행 |
| `setup/ondemand.sh` | `install-<part>` 명령의 실행기 | 부분을 실행한 뒤 실제로 쓸 수 있는지(명령·파일·MCP 등록) 확인한다. 빠진 것이 있으면 목록을 출력하고 1로 종료. 새 부분을 추가하면 여기에 확인 항목도 추가 |
| `setup/filee.sh` | `~/.local/share/filee`, `~/.local/bin/filee` | Filee(오프라인 파일 변환 CLI·앱) 공식 linux-x64 배포본. 버전·SHA256 고정, 실패하면 0이 아닌 코드로 종료. 필요할 때 `install-filee`로 실행 |
| `docs/checks/` | — (설치되지 않음) | 셋업 변경 후 새 세션 점검 기록(공개용 가린 사본)과 목록 [`docs/checks/README.md`](docs/checks/README.md) |
| `scripts/list-merged-branches.sh` | — (설치되지 않음) | 지워도 되는 원격 브랜치 목록. 기본은 `claude/` 접두사, base `main`. base에 없는 커밋이 0개이거나, 머지 커밋이 base에서 도달 가능한(스쿼시·리베이스 머지 포함) PR의 head가 브랜치 끝과 같으면 DELETE, 열린 PR이 있거나 덮지 못한 커밋이 있으면 KEEP. 아무것도 지우지 않고 보고(`--format report`) 또는 삭제 명령(`--format git`/`gh`, 대상 저장소를 URL로 지정하고 브랜치 이름은 셸 이스케이프)만 출력. `gh` 로그인 필요 |

## WHY
- 클라우드 세션 컨테이너는 세션마다 새로 만들어지므로 `~/.claude/` 아래 파일이 사라진다.
- 환경 setup script는 최대 100줄이고 PR 검토·CI를 거치지 않는다.
- 설치 로직을 이 저장소로 옮겨 PR + `lint` 필수 검사를 거치게 한다.

## HOW
클라우드 환경(Default)의 setup script 전문. 새 컨테이너가 만들어질 때마다 root로 실행된다:

```bash
#!/bin/bash
# Default env setup, run as root on a fresh container. Best-effort functions, logs under /tmp; times: /tmp/setup-timing.log
export HOME=/root PATH=/opt/node22/bin:/root/.local/bin:$PATH; G=https://github.com
tick() { echo "[$(date +%T)] $1" >>/tmp/setup-timing.log; }
# 1. claude-dotfiles: clone (3 tries, 5s apart, 120s each), run install.sh. install.sh also writes the on-demand
#    install-<name> commands (omniroute, design-tools, openmontage, remcp, ytshorts) from the repo's setup/<name>.sh
s_dotfiles() {
  local D=/tmp/dotfiles L=/tmp/dotfiles-install.log
  for i in 1 2 3; do rm -rf $D; timeout 120 git clone -q --depth 1 $G/ajinnetworks/claude-dotfiles.git $D >>$L 2>&1 && break; echo "clone try $i failed" >>$L; sleep 5; done
  [ -f $D/install.sh ] && bash $D/install.sh >>$L 2>&1; rm -rf $D
}
# 2. taste-skill (design-taste-frontend): clone or update, symlink into ~/.claude/skills
s_taste() { local T=/root/.claude/skill-repos/taste-skill L=/tmp/taste-skill-install.log
  if [ -d $T/.git ]; then timeout 120 git -C $T pull -q --ff-only >>$L 2>&1; else mkdir -p ${T%/*}; timeout 120 git clone -q --depth 1 $G/leonxlnx/taste-skill $T >>$L 2>&1; fi
  [ -x $T/install.sh ] && bash $T/install.sh >>$L 2>&1
}
# 3. ECC selective install (pinned 2.2.3): workflow-quality + supply-chain + 3 ML skills, no hooks
s_ecc() {
  local L=/tmp/ecc-install.log E="npx -y ecc-universal@2.2.3 install --target claude"
  timeout 300 $E --modules rules-core,agents-core,commands-core,platform-configs,workflow-quality,supply-chain-domain --no-hooks >>$L 2>&1
  timeout 300 $E --skills ml-adoption-playbook,pytorch-patterns,recsys-pipeline-architect >>$L 2>&1
  # undo the installer's includeCoAuthoredBy=false so commit attribution stays as before
  node -e 'const f="/root/.claude/settings.json",fs=require("fs");const s=JSON.parse(fs.readFileSync(f));delete s.includeCoAuthoredBy;fs.writeFileSync(f,JSON.stringify(s,null,2)+"\n")' >>$L 2>&1
}
# 4. 21st MCP plugin (21st-dev/magic-mcp): MCP server + 9 UI skills; skipped if present
s_21st() { local L=/tmp/21st-plugin-install.log
  (claude plugin marketplace list 2>/dev/null | grep -q 21st-dev || timeout 180 claude plugin marketplace add 21st-dev/magic-mcp) >>$L 2>&1
  (claude plugin list 2>/dev/null | grep -q '21st@21st-dev' || timeout 180 claude plugin install 21st@21st-dev --scope user) >>$L 2>&1; }
# 5. motionsites-web-builder skill (pinned a57e6d2) + Python Playwright matching the preinstalled Node one
s_motionsites() { local R=/root/.claude/skill-repos/motionsites C=a57e6d245ec4982fd804db5ac38711569bdfd094 K=/root/.claude/skills/motionsites-web-builder L=/tmp/motionsites-install.log
  [ "$(git -C $R rev-parse HEAD 2>>$L)" = $C ] || { rm -rf $R; git init $R && timeout 99 git -C $R fetch -q --depth=1 $G/Motionsites-AI/claude-skill $C && git -C $R checkout -q FETCH_HEAD;} >>$L 2>&1
  local S=$R/plugins/motionsites-web-builder/skills/motionsites-web-builder V=$(node -p 'require("playwright/package.json").version' 2>>$L)
  [ -f $S/SKILL.md ] && { [ -L $K ] || rm -rf $K; mkdir -p ${K%/*}; ln -sfn $S $K; }; [ -n "$V" ] && pip install -q --break-system-packages "playwright==$V" >>$L 2>&1; }
# 6. humanizer-kr plugin (Korean rewrite skill): tracks latest default branch; add+install if absent, else update marketplace+plugin
s_humanizer() { local L=/tmp/humanizer-kr-install.log M=humanizer-kr-marketplace; local P=humanizer-kr@$M
  (claude plugin marketplace list 2>/dev/null | grep -q $M && timeout 180 claude plugin marketplace update $M || timeout 180 claude plugin marketplace add hjongc/humanizer-kr) >>$L 2>&1
  (claude plugin list 2>/dev/null | grep -q $P && timeout 180 claude plugin update $P || timeout 180 claude plugin install $P --scope user) >>$L 2>&1; }
# Run order (to drop an item, remove its name here)
for s in dotfiles taste ecc 21st motionsites humanizer; do tick "start $s"; s_$s; tick "end $s rc=$?"; done
exit 0
```

- 받아 오기: 최대 3회 시도(간격 5초, 1회 최대 120초). 실패할 때마다 `/tmp/dotfiles-install.log`에 `clone try N failed`를 남긴다. 3회 모두 실패하면 설치를 건너뛰고 세션은 정상 시작된다. 이때 플러그인·OmniRoute·Codex·디자인 도구가 모두 빠진다.
- 구성: 항목마다 함수(`s_<이름>`)로 나뉘고, 맨 아래 실행 순서 줄의 항목(dotfiles, taste, ecc, 21st, motionsites, humanizer)만 시작 시 실행된다. 항목별 시작·종료 시각은 `/tmp/setup-timing.log`.
- 필요할 때만 쓰는 항목: setup script에는 없다. OpenMontage, RE MCP(radare2·YaraFlux), youtube-shorts-factory는 이 저장소의 `setup/<이름>.sh`로 옮겼고, `install.sh`가 `install-openmontage`, `install-remcp`, `install-ytshorts` 명령을 만든다(아래 `ONDEMAND_PARTS`). 그래서 dotfiles 받아 오기가 3회 모두 실패하면 이 명령들도 없다. humanizer-kr 플러그인은 버전을 고정하지 않고 기본 브랜치 최신판을 따른다(설치돼 있으면 marketplace·플러그인 update).
- setup script 자체는 이 저장소 밖(클라우드 환경 설정)에 있어 PR·CI를 거치지 않는다. 위 전문은 참고용 사본이며, 바꿀 때는 양쪽을 함께 고친다.
- 수정: 브랜치 → PR → `lint` 통과 + 리뷰 스레드 모두 해결 → main 머지 → 브랜치 정리 → 다음 새 세션부터 반영. main 직접 push는 막혀 있다.
  - 머지 조건(main 규칙 `protect-main`): 필수 검사 `lint` 통과, 해결되지 않은 리뷰 스레드 0개. Codex 리뷰 지적도 스레드라서, 고친 뒤 해결 처리해야 머지된다.
  - 브랜치 정리: 머지 후 `scripts/list-merged-branches.sh`로 지워도 되는 브랜치를 확인하고, `--format git`이 출력한 명령을 직접 실행한다. 스크립트는 아무것도 지우지 않는다. 클라우드 세션은 브랜치 삭제가 막혀 있으므로(HTTP 403) 로컬 PC에서 실행한다.
- 반영 확인: 셋업 변경을 머지한 뒤 새로 만든 세션에서 읽기 전용 점검을 한 번 돌리고, 결과의 가린 사본을 `docs/checks/`에 남긴다. 절차와 목록은 [`docs/checks/README.md`](docs/checks/README.md).
- 실행 주체 판별: 로그의 `start` 줄에 `boot=`(컨테이너 부팅 시각)과 `since_boot=`(부팅 후 경과 초)가 남는다. setup script 실행이면 보통 부팅 직후(수 분 이내), 세션 중 수동 재실행이면 그보다 크다. 끝 줄의 `took=`는 소요 시간. 판별을 위해 로그를 지우지 말 것(append 전용).
- 필요할 때만 설치하는 부분: `install.sh`의 `ONDEMAND_PARTS`. 세션 시작 때 실행하지 않고, 저장소 사본을 `/usr/local/share/claude-dotfiles`에 남긴 뒤 `/usr/local/bin/install-<part>` 명령을 만든다. OmniRoute를 여기로 옮긴 이유: npm 설치에 깨끗한 컨테이너 기준 약 70초가 들고, 첫 MCP 기동(비밀번호 설정·키 발급·재시작 2회)이 Claude의 MCP 연결 제한 30초를 넘겨 매 세션 연결에 실패했다. 지금은 `install-omniroute`가 첫 준비까지 끝낸다. design-tools(agent-browser·DESIGN.md·Astryx CLI, Figma Context MCP)는 npm 설치가 약 20초로 design-tools 시간의 대부분이라 옮겼고, 기본 라우팅에 쓰는 ui-ux-pro-max 스킬은 `setup/design-skills.sh`로 분리해 시작 때 그대로 설치한다. 그래서 Astryx 최신판도 세션마다가 아니라 `install-design-tools`를 실행할 때 받는다. MCP는 설치 직후가 아니라 그 세션이 쉬었다가 재개될 때 로드된다. 새 세션은 새 컨테이너라 설치한 도구가 없다. `claude/CLAUDE.md`의 "필요할 때 설치하는 도구" 표가 Claude에게 언제 어떤 `install-*`를 실행할지 알려 준다.
- 설치 로그: 시작 시 실행되는 부분은 `/tmp/dotfiles-install.log`. 각 부분은 실패해도 다음 부분을 계속한다. 줄 머리의 `[plugins]`·`[design-skills]`·`[extra-skills]`·`[own-skills]`로 구분. `install-<part>`로 실행하는 부분은 `/tmp/<part>-install.log`(예: `/tmp/omniroute-install.log`)에 따로 남고, 명령이 끝날 때 그 경로를 출력한다.
- 버전 갱신: `setup/design-skills.sh`의 `UUPM_COMMIT`, `setup/design-tools.sh`의 `NPM_TOOLS`, `setup/omniroute.sh`의 `OMNIROUTE_VERSION`, `setup/extra-skills.sh`의 `ICODES_COMMIT`·`ADEBATE_COMMIT`·`ASKILLS_COMMIT`, `setup/filee.sh`의 `FILEE_VERSION`·`FILEE_SHA256`(함께 변경). 새 릴리스를 검토한 뒤에만 올린다. 예외: Astryx CLI(`@astryxdesign/cli@latest`)는 의도적으로 최신판을 따른다.
- 자체 스킬 추가: `skills/<이름>/SKILL.md` 폴더를 만들면 `setup/own-skills.sh`가 다음 세션부터 설치한다. 스킬 안의 `*.sh`도 CI의 bash -n·ShellCheck 대상이다.
- 로컬 점검: `bash -n` + `shellcheck` (모든 `*.sh`), 필요하면 깨끗한 컨테이너에서 `bash install.sh` 실행.
- CI: PR마다 `.github/workflows/check.yml`의 `lint` 잡 실행(bash -n, ShellCheck, 필수 파일·실행 권한, Python·JSON·JS 문법, `tests/` 단위 테스트, 비밀정보 패턴).
- 단위 테스트: `python3 -m unittest discover -s tests -v`

## 보안 규칙
- 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다. 실제 키는 클라우드 환경의 네트워크 프록시가 주입한다.
- `install.sh`는 매 세션 root 권한으로 실행된다. main에 머지할 수 있는 사람은 곧 모든 세션에서 코드를 실행할 수 있다. 협업자 추가·권한 변경에 주의한다.
