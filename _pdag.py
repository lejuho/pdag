#!/usr/bin/env python3
"""_pdag.py — frontmatter query helper for the pdag CLI.
의존성: python3 + pyyaml (Pi 기본/apt install python3-yaml). yq 불필요.
store = $PDAG_HOME/nodes/*.md  (frontmatter + markdown body)
모든 명령은 READ-ONLY except `touch`(access 사이드카) — 노드 md 는 안 건드림.
"""
import sys, os, json, glob, datetime, re

HOME = os.environ.get("PDAG_HOME", os.path.expanduser("~/pdag"))
NODES = os.path.join(HOME, "nodes")

def load(path):
    """returns (meta:dict, body:str). frontmatter 만 YAML 로 파싱."""
    import yaml
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", txt, re.S)
    if not m:
        return {}, txt
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except Exception:
        meta = {}
    return meta, m.group(2)

def nodes():
    for f in sorted(glob.glob(os.path.join(NODES, "*.md"))):
        meta, body = load(f)
        if meta.get("id"):
            yield f, meta, body

def g(meta, path, default=None):
    """dotted get: g(m,'metrics.am_triple')"""
    cur = meta
    for k in path.split("."):
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur

def hi(x):  # imp 높음 임계
    try: return float(x) >= 0.5
    except: return False
def lo(x):  # h_n 낮음 임계
    try: return float(x) < 0.5
    except: return False

def c_surface(scope):
    print(f"{'ID':16} {'STATUS':9} DECISION")
    print(f"{'----':16} {'------':9} --------")
    for f, m, _ in nodes():
        if m.get("node_type", "problem") != "problem": continue
        if scope not in (m.get("scopes") or []): continue
        print(f"{m['id']:16} {str(m.get('status','?')):9} {m.get('decision','') or ''}")

def c_triage():
    rows = []
    for f, m, _ in nodes():
        rec = len(g(m, "metrics.recurrence_to", []) or [])
        con = g(m, "metrics.emergent_typing.contradicts", 0) or 0
        trip = g(m, "metrics.am_triple")
        flags = []
        if rec: flags.append("recurrence(증상패치)")
        if con: flags.append("contradicts(근거반증)")
        tlabel = "—"
        if isinstance(trip, list) and len(trip) == 3:
            imp, hn, mn = trip
            tlabel = f"({imp},{hn},{mn})"
            if hi(imp) and lo(hn):
                flags.append("🔴CRUMPLE" if hi(mn) else "🟡dead-root")
        if flags:
            rows.append((m["id"], ",".join(flags), tlabel))
    print(f"{'ID':16} {'SIGNAL':26} TRIPLE(imp,h_n,m_n)")
    print(f"{'----':16} {'------':26} ----")
    for r in rows:
        print(f"{r[0]:16} {r[1]:26} {r[2]}")
    if not rows:
        print("(triage 큐 비어있음 — 건강하거나 메트릭 미계산)")

def c_wiki():
    for f, m, _ in nodes():
        if m.get("node_type") == "reference":
            print(f"{m['id']:16} {m.get('title','')}")

def c_resume():
    for f, m, _ in nodes():
        if m.get("rationale_provenance") == "human-asserted" and m.get("status") == "solved":
            print(f"{m['id']:16} {m.get('decision') or m.get('title','')}")

def c_loadbearing():
    from collections import Counter
    cnt = Counter()
    for f, m, _ in nodes():
        for e in ("spawns", "same_as", "converges", "reopens"):
            for tgt in (m.get(e) or []):
                cnt[tgt] += 1
    for tid, n in cnt.most_common(20):
        print(f"{n:4}  {tid}")

def c_dag():
    print("digraph G { rankdir=TB; node [shape=box,fontsize=10];")
    styles = {"same_as": ("dashed", "blue", "same_as"),
              "reopens": ("dashed", "red", "reopen"),
              "converges": ("dashed", "green", "converge")}
    for f, m, _ in nodes():
        i = m["id"]
        if m.get("node_type") == "reference":
            print(f'  "{i}" [shape=note];')
        for tgt in (m.get("spawns") or []):
            print(f'  "{i}" -> "{tgt}";')
        for e, (s, c, lbl) in styles.items():
            for tgt in (m.get(e) or []):
                print(f'  "{i}" -> "{tgt}" [style={s},color={c},label="{lbl}"];')
    print("}")

def c_show(nid):
    p = os.path.join(NODES, nid + ".md")
    if not os.path.exists(p): sys.exit(f"no node: {nid}")
    sys.stdout.write(open(p, encoding="utf-8").read())

def c_touch(nid, ctype):
    side = os.path.join(NODES, f".{nid}.access.json")
    data = {"by_type": {}, "last_access": None}
    if os.path.exists(side):
        data = json.load(open(side))
    data["by_type"][ctype] = data["by_type"].get(ctype, 0) + 1
    data["last_access"] = datetime.datetime.now().isoformat(timespec="seconds")
    json.dump(data, open(side, "w"), ensure_ascii=False, indent=0)
    print(f"touched {nid} [{ctype}]: {data['by_type']}")


def _yq(s):
    """free-text 를 안전한 double-quoted YAML 스칼라로. 콜론·%·따옴표 깨짐 방지."""
    s = str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + s + '"'

def _next_id(prefix):
    """prefix 별 최대 번호+1 → P-2026-0007 식. 연도는 현재년."""
    import datetime
    year = datetime.date.today().year
    pat = re.compile(rf"^{re.escape(prefix)}-{year}-(\d+)$")
    mx = 0
    for f, m, _ in nodes():
        mm = pat.match(m.get("id",""))
        if mm: mx = max(mx, int(mm.group(1)))
    return f"{prefix}-{year}-{mx+1:04d}"

def c_quick(argv):
    """pdag quick "<title>" [--scope a,b] [--ref] [--ai] [--type T] [--id ID]
    한 줄 capture. 강제: provenance 출처 명시(--ai 면 ai-generated, 기본 human-asserted),
    id 자동생성. 나머지(decision/rationale/근거)는 비워두고 나중에 채움(status=open)."""
    import datetime, shlex
    title = None; scopes = []; ref = False; ai = False; ptype = ""; nid = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--scope": scopes = [x for x in argv[i+1].split(",") if x]; i += 2
        elif a == "--ref": ref = True; i += 1
        elif a == "--ai": ai = True; i += 1
        elif a == "--type": ptype = argv[i+1]; i += 2
        elif a == "--id": nid = argv[i+1]; i += 2
        elif title is None: title = a; i += 1
        else: i += 1
    if not title:
        sys.exit('usage: pdag quick "<title>" [--scope a,b] [--ref] [--ai] [--type empirical|definitional|value|causal]')
    prefix = "R" if ref else "P"
    if nid is None: nid = _next_id(prefix)
    path = os.path.join(NODES, nid + ".md")
    if os.path.exists(path): sys.exit(f"exists: {nid}")
    prov = "ai-generated" if ai else "human-asserted"
    today = datetime.date.today().isoformat()
    sc = "[" + ", ".join(scopes) + "]"
    if ref:
        fm = f"""---
id: {nid}
title: {_yq(title)}
node_type: reference
status: open
scopes: {sc}
created: {today}
rationale_provenance: {prov}
spawns: []
same_as: []
metrics: {{loadbearing: 0, attention_mismatch: null, am_triple: null, last_computed: null}}
---
## 사실
"""
    else:
        fm = f"""---
id: {nid}
title: {_yq(title)}
node_type: problem
problem_type: {ptype}
status: open
scopes: {sc}
created: {today}
decision:
alternatives: []
rationale:
rationale_provenance: {prov}
predicted: []
predicted_by: {"ai" if ai else "human"}
emergent: []
spawns: []
reopens: []
converges: []
supersedes: []
same_as: []
metrics: {{decomp_entropy: null, loadbearing: 0, recurrence_to: [], emergent_typing: {{entailed: 0, novel: 0, contradicts: 0}}, attention_mismatch: null, am_triple: null, last_computed: null}}
---
## 문제
{title}

## 근거

## 노트
"""
    open(path, "w", encoding="utf-8").write(fm)
    print(f"+ {nid}  [{prov}]  scopes={scopes or '—'}  → 나중에 decision/rationale 채우기")

CMDS = {
    "surface": (c_surface, 1), "triage": (c_triage, 0), "wiki": (c_wiki, 0),
    "resume": (c_resume, 0), "loadbearing": (c_loadbearing, 0), "dag": (c_dag, 0),
    "show": (c_show, 1), "touch": (c_touch, 2), "quick": (c_quick, -1),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        sys.exit("usage: _pdag.py <surface|triage|wiki|resume|loadbearing|dag|show|touch> [args]")
    if not os.path.isdir(NODES):
        sys.exit(f"no store at {NODES} (set PDAG_HOME or run: pdag init)")
    fn, n = CMDS[sys.argv[1]]
    args = sys.argv[2:]
    if n == -1:
        fn(args)
    else:
        if len(args) < n:
            sys.exit(f"'{sys.argv[1]}' needs {n} arg(s)")
        fn(*(args[:n] if n else []))
