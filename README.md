# claude-dotfiles

Claude Code 클라우드 세션용 사용자 설정과 설치 스크립트.

## WHAT
| 경로 | 설치 위치 / 역할 | 내용 |
|---|---|---|
| `install.sh` | 진입점 (setup script가 실행) | CLAUDE.md 복사 후 `setup/*.sh`(plugins → design-skills → extra-skills → own-skills)를 순서대로 실행. `ONDEMAND_PARTS`(현재 omniroute, design-tools)는 시작 때 실행하지 않고 `install-<part>` 명령만 만든다 |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 디자인·UI·문서·브라우저 작업의 스킬 우선순위 |
| `setup/plugins.sh` | — | 플러그인: anthropics/skills 3종, legalize-kr(+MCP 차단), Codex 플러그인·CLI |
| `setup/codex-default-model.py` | `~/.codex/config.toml` | 기본 모델을 TOML 루트에 설정(없을 때만, 기존 표 보존) |
| `setup/deny-legalize-mcp.py` | `~/.claude/settings.json` | legalize-kr 번들 MCP 서버를 `deniedMcpServers`에 등록 |
| `setup/omniroute.sh` | — | OmniRoute 게이트웨이 설치 + `omniroute` MCP 등록. 필요할 때 `install-omniroute`로 실행(세션 시작 때는 실행 안 함) |
| `omniroute/seed.json`, `seed.mjs` | `/usr/local/share/omniroute/` | 프로바이더·콤보 시드 |
| `omniroute/omniroute-mcp.sh` | `/usr/local/bin/omniroute-mcp` | MCP stdio 래퍼 |
| `setup/extra-skills.sh` | `~/.claude/skills/` | 서드파티 프롬프트 전용 스킬. claude-illegal-codes 5종(china-maxing, aura-farming, 67, crash-out, larp), 커밋 고정 |
| `setup/own-skills.sh` | `~/.claude/skills/` | 이 저장소의 `skills/*/` 를 복사(SKILL.md 있는 폴더만). music-shorts-factory용 한글 폰트(fonts-nanum)가 없으면 apt로 설치(약 3초) |
| `skills/music-shorts-factory/` | `~/.claude/skills/music-shorts-factory/` | 자체 보유 곡으로 60초 음악감상 쇼츠 제작 스킬. youtube-shorts-factory를 음악용으로 고친 버전. `scripts/assemble.sh`(ffmpeg 조립)는 세션 시작 때 실행되지 않는다 |
| `setup/design-skills.sh` | `~/.claude/skills/` | ui-ux-pro-max 스킬 7종(커밋 고정). 세션 시작 때 실행(약 1초) |
| `setup/design-tools.sh` | npm 전역, `~/.claude/skills/` 등 | agent-browser·DESIGN.md·Astryx CLI(+ agent-browser·Astryx 스킬), Figma Context MCP. 필요할 때 `install-design-tools`로 실행(npm 약 20초, 세션 시작 때는 실행 안 함) |
| `docs/checks/` | — (설치되지 않음) | 셋업 변경 후 새 세션 점검 기록(공개용 가린 사본)과 목록 [`docs/checks/README.md`](docs/checks/README.md) |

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
# 1. claude-dotfiles: clone (3 tries, 5s apart, 120s each), run install.sh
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
# 3. youtube-shorts-factory skill + its Python dependency (on demand, not run at start: install-ytshorts)
s_ytshorts() { local Y=/root/.claude/skills/youtube-shorts-factory L=/tmp/ytshorts-install.log
  if [ -d $Y/.git ]; then timeout 120 git -C $Y pull -q --ff-only >>$L 2>&1; else mkdir -p ${Y%/*}; timeout 120 git clone -q --depth 1 $G/ninestonelee/youtube-shorts-factory $Y >>$L 2>&1; fi
  pip install -q youtube-transcript-api >>$L 2>&1
}
# 4. ECC selective install (pinned 2.2.3): workflow-quality + supply-chain + 3 ML skills, no hooks
s_ecc() {
  local L=/tmp/ecc-install.log E="npx -y ecc-universal@2.2.3 install --target claude"
  timeout 300 $E --modules rules-core,agents-core,commands-core,platform-configs,workflow-quality,supply-chain-domain --no-hooks >>$L 2>&1
  timeout 300 $E --skills ml-adoption-playbook,pytorch-patterns,recsys-pipeline-architect >>$L 2>&1
  # undo the installer's includeCoAuthoredBy=false so commit attribution stays as before
  node -e 'const f="/root/.claude/settings.json",fs=require("fs");const s=JSON.parse(fs.readFileSync(f));delete s.includeCoAuthoredBy;fs.writeFileSync(f,JSON.stringify(s,null,2)+"\n")' >>$L 2>&1
}
# 5. OpenMontage (on demand, not run at start): clone or update, make setup + dev deps + Piper voice, Remotion uses preinstalled Chrome
s_openmontage() {
  local O=/home/user/openmontage L=/tmp/openmontage-install.log
  if [ -d $O/.git ]; then timeout 120 git -C $O pull -q --ff-only >>$L 2>&1
  else mkdir -p /home/user; timeout 180 git clone -q --depth 1 $G/openmontageinc/openmontage $O >>$L 2>&1; fi
  [ -f $O/Makefile ] || return 0
  (cd $O && timeout 900 make setup) >>$L 2>&1
  (cd $O && timeout 300 .venv/bin/python -m pip install -q -r requirements-dev.txt) >>$L 2>&1
  mkdir -p /root/.piper/models
  (cd $O && timeout 180 .venv/bin/python -m piper.download_voices --download-dir /root/.piper/models en_US-lessac-medium) >>$L 2>&1
  git -C $O checkout -q -- remotion-composer/package-lock.json 2>/dev/null
  local R=$O/remotion-composer/node_modules/.remotion/chrome-headless-shell
  local M=$O/remotion-composer/node_modules/@remotion/renderer/dist/esm/index.mjs
  local H=$(ls -d /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64 2>/dev/null | tail -1)
  local V=$(grep -o 'TESTED_VERSION = "[0-9.]*"' $M 2>/dev/null | grep -o '[0-9][0-9.]*[0-9]')
  if [ -n "$H" ] && [ -n "$V" ]; then mkdir -p $R/linux64 && ln -sfn $H $R/linux64/chrome-headless-shell-linux64 && printf %s "$V" >$R/VERSION; fi
}
# 6. RE MCP (on demand, not run at start): radare2 6.2.6 + r2mcp 1.9.0 + YaraFlux (fork, pinned 1c4769d) under /opt/mcp; skipped if present
s_remcp() {
  local M=/opt/mcp L=/tmp/remcp-install.log; local S=$M/src Y=$M/YaraFlux
  mkdir -p $S $M/bin $M/samples
  if ! command -v r2mcp >/dev/null; then
    rm -rf $S/radare2 $S/radare2-mcp
    timeout 300 git clone -q --depth 1 -b 6.2.6 $G/radareorg/radare2 $S/radare2 >>$L 2>&1
    timeout 300 git clone -q --depth 1 -b 1.9.0 $G/radareorg/radare2-mcp $S/radare2-mcp >>$L 2>&1
    (cd $S/radare2 && ./configure --prefix=/usr/local && make -j"$(nproc)" && make install && ldconfig) >>$L 2>&1
    (cd $S/radare2-mcp && ./configure --prefix=/usr/local && make -j"$(nproc)" && make install) >>$L 2>&1
  fi
  if [ ! -x $Y/.venv/bin/python ]; then
    rm -rf $Y; timeout 300 git clone -q $G/lwsinclair/YaraFlux $Y >>$L 2>&1 && git -C $Y checkout -q 1c4769d >>$L 2>&1
    if [ -f $Y/uv.lock ]; then (cd $Y && L=$L sh -c '
      sed -i "s|^packages = \[\"yaraflux_mcp_server\", \"yaraflux_mcp_server.routers\"\]$||" pyproject.toml
      sed -i "0,/^\[tool.black\]/s//[tool.setuptools.packages.find]\nwhere = [\"src\"]\n\n[tool.black]/" pyproject.toml
      uv venv -q -p 3.13 .venv && uv export --frozen --no-dev --no-hashes --no-emit-project -q > .req.txt
      uv pip install -q -p .venv/bin/python -r .req.txt && uv pip install -q -p .venv/bin/python --no-deps .') >>$L 2>&1; fi
  fi
  if [ -f $Y/.env ] && grep -q "^ADMIN_PASSWORD=" $Y/.env && ! grep -q "^# regenerated" $Y/.env; then
    python3 -I - $Y/.env $Y/data <<'PY' >>$L 2>&1
import re, secrets, sys
p, d = sys.argv[1], sys.argv[2]; s = open(p).read()
v = {"JWT_SECRET_KEY": secrets.token_hex(32), "ADMIN_PASSWORD": secrets.token_urlsafe(24), "DEBUG": "false", "HOST": "127.0.0.1",
     "STORAGE_DIR": d, "YARA_RULES_DIR": d + "/rules", "YARA_SAMPLES_DIR": d + "/samples", "YARA_RESULTS_DIR": d + "/results"}
for k, x in v.items(): s = re.sub(rf"^{k}=.*$", f"{k}={x}", s, flags=re.M)
open(p, "w").write("# regenerated locally\n" + s)
PY
    chmod 600 $Y/.env; mkdir -p $Y/data
  fi
  printf '#!/bin/sh\ncd %s || exit 1\nexec %s/.venv/bin/python -m yaraflux_mcp_server.mcp_server --transport stdio "$@"\n' $Y $Y >$M/bin/yaraflux-mcp
  chmod +x $M/bin/yaraflux-mcp
  claude mcp get radare2 >/dev/null 2>&1 || claude mcp add -s user radare2 -- /usr/local/bin/r2mcp -s $M/samples >>$L 2>&1
  claude mcp get yaraflux >/dev/null 2>&1 || claude mcp add -s user yaraflux -- $M/bin/yaraflux-mcp >>$L 2>&1
}
# 7. 21st MCP plugin (21st-dev/magic-mcp): MCP server + 9 UI skills; skipped if present
s_21st() { local L=/tmp/21st-plugin-install.log
  (claude plugin marketplace list 2>/dev/null | grep -q 21st-dev || timeout 180 claude plugin marketplace add 21st-dev/magic-mcp) >>$L 2>&1
  (claude plugin list 2>/dev/null | grep -q '21st@21st-dev' || timeout 180 claude plugin install 21st@21st-dev --scope user) >>$L 2>&1; }
# 8. motionsites-web-builder skill (pinned a57e6d2) + Python Playwright matching the preinstalled Node one
s_motionsites() { local R=/root/.claude/skill-repos/motionsites C=a57e6d245ec4982fd804db5ac38711569bdfd094 K=/root/.claude/skills/motionsites-web-builder L=/tmp/motionsites-install.log
  [ "$(git -C $R rev-parse HEAD 2>>$L)" = $C ] || { rm -rf $R; git init $R && timeout 99 git -C $R fetch -q --depth=1 $G/Motionsites-AI/claude-skill $C && git -C $R checkout -q FETCH_HEAD;} >>$L 2>&1
  local S=$R/plugins/motionsites-web-builder/skills/motionsites-web-builder V=$(node -p 'require("playwright/package.json").version' 2>>$L)
  [ -f $S/SKILL.md ] && { [ -L $K ] || rm -rf $K; mkdir -p ${K%/*}; ln -sfn $S $K; }; [ -n "$V" ] && pip install -q --break-system-packages "playwright==$V" >>$L 2>&1; }
# 9. humanizer-kr plugin (Korean rewrite skill): tracks latest default branch; add+install if absent, else update marketplace+plugin
s_humanizer() { local L=/tmp/humanizer-kr-install.log M=humanizer-kr-marketplace; local P=humanizer-kr@$M
  (claude plugin marketplace list 2>/dev/null | grep -q $M && timeout 180 claude plugin marketplace update $M || timeout 180 claude plugin marketplace add hjongc/humanizer-kr) >>$L 2>&1
  (claude plugin list 2>/dev/null | grep -q $P && timeout 180 claude plugin update $P || timeout 180 claude plugin install $P --scope user) >>$L 2>&1; }
# On-demand items (not run at start): each becomes a command to run when needed, install-<name>
for s in openmontage remcp ytshorts; do B=/usr/local/bin/install-$s
  { echo '#!/bin/bash'; echo "export HOME=$HOME PATH=$PATH G=$G"; declare -f s_$s; echo "s_$s; echo 'done, log: /tmp/$s-install.log'"; } >$B; chmod +x $B; done
# Run order (to drop an item, remove its name here)
for s in dotfiles taste ecc 21st motionsites humanizer; do tick "start $s"; s_$s; tick "end $s rc=$?"; done
exit 0
```

- 받아 오기: 최대 3회 시도(간격 5초, 1회 최대 120초). 실패할 때마다 `/tmp/dotfiles-install.log`에 `clone try N failed`를 남긴다. 3회 모두 실패하면 설치를 건너뛰고 세션은 정상 시작된다. 이때 플러그인·OmniRoute·Codex·디자인 도구가 모두 빠진다.
- 구성: 항목마다 함수(`s_<이름>`)로 나뉘고, 맨 아래 실행 순서 줄의 항목(dotfiles, taste, ecc, 21st, motionsites, humanizer)만 시작 시 실행된다. 항목별 시작·종료 시각은 `/tmp/setup-timing.log`.
- 필요할 때만 쓰는 항목: OpenMontage, RE MCP(radare2·YaraFlux), youtube-shorts-factory는 시작 시 실행하지 않고 `install-openmontage`, `install-remcp`, `install-ytshorts` 명령으로 설치한다. humanizer-kr 플러그인은 버전을 고정하지 않고 기본 브랜치 최신판을 따른다(설치돼 있으면 marketplace·플러그인 update).
- setup script 자체는 이 저장소 밖(클라우드 환경 설정)에 있어 PR·CI를 거치지 않는다. 위 전문은 참고용 사본이며, 바꿀 때는 양쪽을 함께 고친다.
- 수정: 브랜치 → PR → `lint` 통과 → main 머지 → 다음 새 세션부터 반영. main 직접 push는 막혀 있다.
- 반영 확인: 셋업 변경을 머지한 뒤 새로 만든 세션에서 읽기 전용 점검을 한 번 돌리고, 결과의 가린 사본을 `docs/checks/`에 남긴다. 절차와 목록은 [`docs/checks/README.md`](docs/checks/README.md).
- 실행 주체 판별: 로그의 `start` 줄에 `boot=`(컨테이너 부팅 시각)과 `since_boot=`(부팅 후 경과 초)가 남는다. setup script 실행이면 보통 부팅 직후(수 분 이내), 세션 중 수동 재실행이면 그보다 크다. 끝 줄의 `took=`는 소요 시간. 판별을 위해 로그를 지우지 말 것(append 전용).
- 필요할 때만 설치하는 부분: `install.sh`의 `ONDEMAND_PARTS`. 세션 시작 때 실행하지 않고, 저장소 사본을 `/usr/local/share/claude-dotfiles`에 남긴 뒤 `/usr/local/bin/install-<part>` 명령을 만든다. OmniRoute를 여기로 옮긴 이유: npm 설치에 깨끗한 컨테이너 기준 약 70초가 들고, 첫 MCP 기동(비밀번호 설정·키 발급·재시작 2회)이 Claude의 MCP 연결 제한 30초를 넘겨 매 세션 연결에 실패했다. design-tools(agent-browser·DESIGN.md·Astryx CLI, Figma Context MCP)는 npm 설치가 약 20초로 design-tools 시간의 대부분이라 옮겼고, 기본 라우팅에 쓰는 ui-ux-pro-max 스킬은 `setup/design-skills.sh`로 분리해 시작 때 그대로 설치한다. 그래서 Astryx 최신판도 세션마다가 아니라 `install-design-tools`를 실행할 때 받는다. 실행 후 새 세션을 시작해야 `omniroute` MCP가 로드된다. `claude/CLAUDE.md`의 "필요할 때 설치하는 도구" 표가 Claude에게 언제 어떤 `install-*`를 실행할지 알려 준다.
- 설치 로그: `/tmp/dotfiles-install.log`. 각 부분은 실패해도 다음 부분을 계속한다. 줄 머리의 `[plugins]`·`[design-skills]`·`[extra-skills]`·`[own-skills]`·`[design-tools]`·`[omniroute]`로 구분.
- 버전 갱신: `setup/design-skills.sh`의 `UUPM_COMMIT`, `setup/design-tools.sh`의 `NPM_TOOLS`, `setup/omniroute.sh`의 `OMNIROUTE_VERSION`, `setup/extra-skills.sh`의 `ICODES_COMMIT`. 새 릴리스를 검토한 뒤에만 올린다. 예외: Astryx CLI(`@astryxdesign/cli@latest`)는 의도적으로 최신판을 따른다.
- 자체 스킬 추가: `skills/<이름>/SKILL.md` 폴더를 만들면 `setup/own-skills.sh`가 다음 세션부터 설치한다. 스킬 안의 `*.sh`도 CI의 bash -n·ShellCheck 대상이다.
- 로컬 점검: `bash -n` + `shellcheck` (모든 `*.sh`), 필요하면 깨끗한 컨테이너에서 `bash install.sh` 실행.
- CI: PR마다 `.github/workflows/check.yml`의 `lint` 잡 실행(bash -n, ShellCheck, 필수 파일·실행 권한, Python·JSON·JS 문법, `tests/` 단위 테스트, 비밀정보 패턴).
- 단위 테스트: `python3 -m unittest discover -s tests -v`

## 보안 규칙
- 공개 저장소다. 비밀정보(API 키, 토큰, 내부 호스트명)를 넣지 않는다. 실제 키는 클라우드 환경의 네트워크 프록시가 주입한다.
- `install.sh`는 매 세션 root 권한으로 실행된다. main에 머지할 수 있는 사람은 곧 모든 세션에서 코드를 실행할 수 있다. 협업자 추가·권한 변경에 주의한다.
