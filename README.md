# pdag — problem-DAG CLI (Raspberry Pi / Linux 헤드리스)

flat md store(`nodes/*.md`, frontmatter=YAML) 위의 read-only projection CLI.
Obsidian/Dataview/yq 불필요. **python3 + pyyaml** 만 있으면 Pi 헤드리스에서 완결.

## 구성
- `pdag` — bash 디스패처 (UX, init/new, dag-svg)
- `_pdag.py` — frontmatter 파서 + 쿼리 (python3+pyyaml)
- `AGENTS.md` — Pi 코딩에이전트 운영 계약 (스펙과 함께 줄 것)

## 설치 (Pi) — 코드는 SD카드, store는 하드 (물리 분리)

**두 가지는 다른 것이고 물리적으로 갈라 둔다:**
- **코드** (`pdag`, `_pdag.py`, `AGENTS.md`, `README.md`) — 작고(~12KB) 안 변함 → SD카드(루트FS).
- **store** (`nodes/*.md` + git) — 커지고 자주 쓰임 → **하드** (`PDAG_HOME`).

분리 이유는 *용량이 아니라 SD 쓰기 수명*이다. md 는 텍스트라 노드 수천 개도 몇 MB뿐 — SD 용량은 안 터진다. 진짜 이유: `pdag quick`·git commit 마다 쓰기가 일어나는데, 잦은 쓰기를 SD에 두면 카드가 wear-out 으로 빨리 죽는다. store 를 하드(SSD/HDD)에 두면 쓰기 내구성이 보호되고, 백업·이동 단위도 명확해진다.

```bash
# 0) 의존성
sudo apt install -y python3-yaml graphviz ripgrep   # pyyaml 핵심, graphviz=dag-svg, rg=선택

# 1) 코드 → SD카드 (PATH 어딘가. ~/.local/bin 은 루트FS=SD)
install -m755 pdag _pdag.py ~/.local/bin/
#    ※ pdag 와 _pdag.py 는 반드시 같은 디렉토리 (디스패처가 옆의 헬퍼를 찾음)

# 2) store → 하드. 자동마운트 + PDAG_HOME 영구 등록
#    /etc/fstab 에 하드 마운트를 걸어 둘 것 (재부팅 후 하드가 늦게 올라오면 store 를 못 찾음)
echo 'export PDAG_HOME=/mnt/hdd/pdag' >> ~/.bashrc && source ~/.bashrc
pdag init        # /mnt/hdd/pdag/nodes/ + git + .gitignore 생성

# 3) 시작
pdag quick "첫 결정" --scope test
```

`AGENTS.md`/`README.md` 는 참조 문서라 어디 둬도 되지만, store 맥락이 모이도록 하드의 `$PDAG_HOME` 옆에 같이 두면 깔끔하다.

**주의:** 하드가 마운트 안 된 채 `pdag` 를 치면 `PDAG_HOME` 이 빈 경로를 가리켜 `no store at ...` 로 멈춘다(조용히 실패하진 않음). `/etc/fstab` 자동마운트로 예방.

## 사용
```bash
pdag quick "<title>" [--scope a,b] [--ai] [--ref] [--type T]   # ★ 한 줄 capture (가장 자주 쓸 것)
pdag new P-2026-0001        # 전체 템플릿 (decision/rationale 까지 바로 채울 때, grain 체크리스트 포함)
pdag surface chainlens      # scope 필터 뷰
pdag triage                 # raw OR 3피더 (recurrence ∪ contradicts ∪ crumple). 스칼라 랭킹 아님
pdag wiki                   # reference 노드 = 위키
pdag resume                 # human-asserted & solved (내가 푼 것만)
pdag loadbearing            # in-degree top20 (root 석출)
pdag dag-svg                # Graphviz 로 dag.svg 렌더
pdag touch P-... pev        # access 증분 (사이드카, git 안 더럽힘)
```

### `pdag quick` — 한 줄 capture (주력 입력 경로)
마찰 최소화가 목적. **id 자동생성 + provenance 강제**만 처리하고 나머지(decision/rationale)는 비운 채 `status: open` 으로 깐다. 나중에 `pdag show <id>` 로 열어 채운다.
```bash
pdag quick "café 전력 정책: 좌석 수율 vs 충전"      # → P-2026-0001 (human-asserted)
pdag quick "51% 규칙 우회 가능?" --scope krw --type definitional
pdag quick "에이전트가 제안한 UI 위치" --ai          # → ai-generated, predicted_by: ai
pdag quick "전자증권법 2027.2 발효" --ref            # → R-..., reference 노드(=위키)
```
- 콜론·%·따옴표가 title 에 있어도 안전 (double-quoted YAML 로 이스케이프).
- `--ai` 안 붙이면 기본 `human-asserted`. **네가 만든 노드면 생략, 에이전트가 만들면 반드시 `--ai`.**

### capture 철학 — selective, not exhaustive
모든 결정을 잡으려 하지 마라(마찰에 깔려 며칠 만에 버림). **"나중에 마음 바뀔 것 같은" 또는 "AI가 했는지 내가 했는지 헷갈릴" 결정만** 노드로. reopen 비용과 provenance 가 실제로 문제되는 지점이 거기다. 나머지는 안 잡아도 된다.

## 아키텍처 불변식 (스펙 §0 요약)
- **store 하나, 뷰는 전부 projection.** 이 CLI·Obsidian·웹은 같은 md 를 읽는 독립 뷰.
- **편집은 두 길:** SSH+터미널 에디터, 또는 노트북 Obsidian 이 Pi 폴더 마운트(sshfs/Syncthing) — Obsidian 을 *편집기로만*, store 는 Pi.
- **access 사이드카 분리:** `.{id}.access.json` 는 기계 트래픽 → .gitignore. 노드 md 의 git diff = *결정 변경 전용*.
- **무거운 메트릭은 Pi 밖:** decomp_entropy/NLI/임베딩은 노트북·API 에서 계산해 frontmatter 에 결과만 써넣기 (CAIRN 의 "결정론 코어를 LLM 에서 격리" 와 동형).

## 웹 뷰 (나중)
Pi 가 늘 켜진 서버라 read-only 웹 projection 호스트로 적합. 단:
- Obsidian 을 노출하지 말 것 → md 폴더를 읽는 *독립 프로세스*로.
- **localhost 바인딩 + Tailscale/인증 뒤로.** raw 포트(0.0.0.0) 공개 금지 — store 에 provenance·전략 결정이 들어있다.

## self-check
```bash
PDAG_HOME=/tmp/pdag-test pdag init
# nodes/ 에 샘플 노드 몇 개 넣고:
PDAG_HOME=/tmp/pdag-test pdag triage   # 트리플 패턴으로 CRUMPLE 떠야 정상
```
