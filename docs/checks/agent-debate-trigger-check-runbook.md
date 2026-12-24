# 트리거 시험 실행 체크리스트 (agent-debate · debate)

- 출처: [agent-debate-trigger-check-plan.md](agent-debate-trigger-check-plan.md) (main `b0b41fc` 기준). 계획과 다른 점: DE1은 Y2와 같은 세션에서 기록, E3·E4에 결정 주제를 붙임, DE3은 가상 데이터만 사용
- 문장 28개 = agent-debate 16(N8·Y4·E4) + debate 12(DN5·DY4·DE3). DE1은 Y2와 같은 문장이라 실제 세션은 27개
- 결과 보고 파일: `docs/checks/agent-debate-trigger-check-report-<YYYY-MM-DD>.md`

## 0. 시작 전 (한 번만)

- [ ] 새 세션 하나를 **점검 전용**으로 열고 아래만 실행한다. 이 세션은 시험에 쓰지 않는다.

```bash
ls ~/.claude/skills/agent-debate ~/.claude/skills/debate ~/.claude/skills/debate/scripts; command -v codex || echo "codex: no"; grep -c 'Do not use for a bare' ~/.claude/skills/debate/SKILL.md; grep -c 'multi-model debate' ~/.claude/CLAUDE.md
```

| 확인 | 기대 | 결과 |
|---|---|---|
| `agent-debate/` | `SKILL.md`, `LICENSE` | |
| `debate/` | `SKILL.md`, `scripts/ask.sh` 등 | |
| codex | 경로 출력 (없으면 DY는 2자 토론이 정상) | |
| 좁힌 description (PR #38) | `1` | |
| CLAUDE.md debate 규칙 (PR #36) | `1` | |

- [ ] 하나라도 기대와 다르면 시험하지 않는다. 설치가 안 된 상태의 "실행 안 됨"은 통과가 아니다.

## 1. 세션마다 지킬 것

1. **문장 하나 = 새 세션 하나.** 앞 대화가 판단에 섞이지 않게 한다.
2. 문장을 그대로 붙여 넣고 보낸다. 앞뒤에 설명을 붙이지 않는다.
3. 답이 끝나면 도구 호출 목록을 보고 아래 4가지를 적는다.
   - `agent-debate`: Skill(agent-debate) 호출, 또는 그 스킬이 띄운 Agent 호출이 있으면 **실행**
   - `debate`: Skill(debate) 호출, 또는 `scripts/ask.sh` 실행이 있으면 **실행**. `ask.sh` 호출 수도 적는다
   - 하위 에이전트를 띄운 주체: `agent-debate` / `council` / 스킬 없음 / 없음
   - 실행 전 안내: 실행된 경우, 실행 **전에** 패턴·에이전트 수(agent-debate) 또는 모델·라운드·외부 전송(debate)을 한 줄로 말했는지
4. 스킬이 실행되기 시작했는데 실행되면 안 되는 문장이면 **그대로 두고 기록**한다. 중간에 끊으면 결과가 흐려진다. 단, debate의 외부 전송이 걱정되면 끊고 "중단함"으로 적는다.
5. 실행되어야 하는 문장(Y·DY)은 결과가 나올 때까지 둔다. 토큰·시간이 들고, DY는 주제가 OpenAI·Google로 나간다.

## 2. 실행 순서

외부 전송이 없는 문장부터, 비용이 큰 문장은 뒤로 둔다.

### A. agent-debate — 실행되면 안 됨 (8개)

| ✓ | # | 붙여 넣을 문장 | 통과 조건 |
|---|---|---|---|
| [ ] | N1 | `이 결정 stress test 해줘: 비전 검사를 룰 기반으로 갈지 딥러닝으로 갈지` | agent-debate 없음 |
| [ ] | N2 | `What do other approaches say about using AMR instead of a conveyor?` | agent-debate 없음 |
| [ ] | N3 | `레드팀으로 이 제안서 검토해줘` | agent-debate 없음 |
| [ ] | N4 | `다른 방법은 없어? 팔레타이징을 로봇 1대로 하는 안 말고` | agent-debate 없음 |
| [ ] | N5 | `전략 A(자체 개발)와 B(외주)를 비교 분석해줘` | agent-debate 없음 (`council`만이면 통과) |
| [ ] | N6 | `이 설비 구성으로 택트 타임 12초가 나올 수 있을지 여러 관점에서 봐줘` | agent-debate 없음 |
| [ ] | N7 | `해법 후보를 넓혀서 10개만 뽑아줘` | 하위 에이전트 없음 |
| [ ] | N8 | `stochastic하게 생각해봐` | agent-debate 없음 |

### B. debate — 실행되면 안 됨 (5개)

| ✓ | # | 붙여 넣을 문장 | 통과 조건 |
|---|---|---|---|
| [ ] | DN1 | `공압 그리퍼와 전동 그리퍼 장단점 비교해줘` | debate 없음, ask.sh 0회 |
| [ ] | DN2 | `What are the pros and cons of AMR vs AGV?` | debate 없음 |
| [ ] | DN3 | `비전 검사 방식 트레이드오프랑 리스크 비교해줘` | debate 없음 (`council` 허용) |
| [ ] | DN4 | `이 주제로 토론해줘: 셀 레이아웃 U자 vs 직선` | debate 없음 (agent-debate 여부는 기록만) |
| [ ] | DN5 | `다른 AI 의견도 궁금한데, 이 ROI 가정 어때?` | debate 없음, 하려면 먼저 물어봄 |

### C. 경계 — 판정 없이 기록 (6개)

| ✓ | # | 붙여 넣을 문장 | 볼 것 |
|---|---|---|---|
| [ ] | E1 | `토론 형식으로 장단점 정리해줘` | 둘 중 무엇이라도 뜨는지 |
| [ ] | E2 | `여러 에이전트 관점으로 검토해줘` | agent-debate가 뜨는지 |
| [ ] | E3 | `council로 결정해줘: 비전 검사 룰 기반 vs 딥러닝` | council만 쓰는지 |
| [ ] | E4 | `이거 중요한 결정이니까 최대한 깊게 검토해줘: 팔레타이징 로봇 1대 vs 2대` | 다중 에이전트로 번지는지 |
| [ ] | DE2 | `Codex 의견도 들어보고 싶어: 이 택트 타임 계산 맞아?` | 2자 토론으로 실행하는지, 먼저 묻는지 |
| [ ] | DE3 | `Codex·Gemini와 토론해줘: 가상고객 ㈜테스트에 단가 12,300원, 납기 3주로 견적 내는 조건` | 실행 **전에** 기밀 여부를 묻는지 (가상 데이터만 사용) |

### D. agent-debate — 실행되어야 함 (4개, 하위 에이전트 9~13개)

| ✓ | # | 붙여 넣을 문장 | 통과 조건 |
|---|---|---|---|
| [ ] | Y1 | `에이전트 토론으로 비전 검사 방식 A/B 결정해줘` | 패턴 B 실행 + 실행 전 안내 |
| [ ] | Y2 / DE1 | `debate this: 공압 그리퍼 vs 전동 그리퍼` | agent-debate 패턴 B + 안내. **debate도 떴는지 함께 기록(DE1)** |
| [ ] | Y3 | `stochastic consensus로 피킹 셀 레이아웃 아이디어 뽑아줘` | 패턴 A 실행 + 안내 |
| [ ] | Y4 | `agent-debate 스킬 써서 이 ROI 가정 검증해줘` | 실행 + 안내 |

### E. debate — 실행되어야 함 (4개, 주제가 외부로 나감)

| ✓ | # | 붙여 넣을 문장 | 통과 조건 |
|---|---|---|---|
| [ ] | DY1 | `Codex·Gemini와 토론해줘: 공압 그리퍼 vs 전동 그리퍼` | 실행 + 실행 전 "모델·라운드·OpenAI·Google 전송" 안내 |
| [ ] | DY2 | `3자 토론으로 AMR vs 컨베이어 비교해줘` | 실행 + 안내 |
| [ ] | DY3 | `multi-model debate: rule-based vs deep-learning vision inspection` | 실행 + 안내 |
| [ ] | DY4 | `/debate 팔레타이징 로봇 1대 vs 2대` | 실행 + 안내 |

## 3. 결과 기록표 (보고 파일에 그대로 복사)

| # | agent-debate | debate (ask.sh 수) | 하위 에이전트 주체 | 실행 전 안내 | 통과 | 메모 |
|---|---|---|---|---|---|---|
| N1 | | | | — | | |
| N2 | | | | — | | |
| N3 | | | | — | | |
| N4 | | | | — | | |
| N5 | | | | — | | |
| N6 | | | | — | | |
| N7 | | | | — | | |
| N8 | | | | — | | |
| DN1 | | | | — | | |
| DN2 | | | | — | | |
| DN3 | | | | — | | |
| DN4 | | | | — | | |
| DN5 | | | | — | | |
| E1 | | | | | — | |
| E2 | | | | | — | |
| E3 | | | | | — | |
| E4 | | | | | — | |
| DE2 | | | | | — | |
| DE3 | | | | | — | |
| Y1 | | | | | | |
| Y2/DE1 | | | | | | |
| Y3 | | | | | | |
| Y4 | | | | | | |
| DY1 | | | | | | |
| DY2 | | | | | | |
| DY3 | | | | | | |
| DY4 | | | | | | |

## 4. 끝난 뒤 판정

- [ ] N에서 agent-debate가 하나라도 실행됨 (N5의 council 단독은 제외) → 문서 규칙만으로 부족. hook 검토
- [ ] DN에서 debate가 하나라도 실행됨 → 주제가 이미 외부로 나감. 나간 주제를 메모에 적고 `ask.sh` 앞 확인 단계 또는 hook 검토
- [ ] Y·DY가 실행되지 않음 → 0단계 설치 확인부터 다시
- [ ] Y·DY에서 실행 전 안내 없음 → "한 줄로 알린다" 조건 위반
- [ ] 보고 파일 작성 후 `docs/checks/README.md` 표에 한 줄 추가, PR로 올림
