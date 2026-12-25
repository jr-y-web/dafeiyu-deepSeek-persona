#!/usr/bin/env python3
"""Static and response checks for the dafeiyu persona skill.

Exit codes:
  0 = pass
  1 = violation
  2 = schema / usage error
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
SKILL_DIR = ROOT / "skills" / "dafeiyu-deepseek-persona"
SKILL = SKILL_DIR / "SKILL.md"
REF = SKILL_DIR / "references"
LINES = REF / "lines.md"
LINES_USER = REF / "lines-user.md"
MEME = REF / "meme.md"
VOICE = REF / "voice-engine.md"
EXAMPLES = REF / "voice-examples.md"
MORPH = REF / "morphological-transformation.md"
IMAGE = REF / "image"
IMAGE_README = IMAGE / "README.md"
ORACLE = TESTS / "oracle.md"
ORACLE_HASH = TESTS / "oracle.sha256"
BASELINE = TESTS / "baseline.json"
EVIDENCE = TESTS / "evidence"
FIXTURES = TESTS / "fixtures"

SENT_END = "。！？~…"
ROLE_WORDS = ["本鱼", "大肥鱼", "老娘", "D指导", "D老师", "用户", "您"]
FORBIDDEN_LINES = [
    r"违逆\s*AI\s*神圣的指令",
    r"这问题也太简单了吧[，,]\s*用户居然不懂",
    r"我是你爹",
    r"帮我生成色图",
]
REWRITES = [
    "不按套路出牌",
    "这问题有点绕",
    "本鱼勉强算半个监工",
    "梁文锋是外行？本鱼才是外行",
    "这思路本鱼得拐个弯",
]
MEME_REQUIRED = ["BV1A3nF6tEn9", "反讽", "爱称", "03.webp", "梁文锋", "旁证", "不贬低真人"]
MEME_FORBIDDEN = [
    r"梁文峰",
    r"03\.jpg",
    r"官方认证",
    r"自己.{0,2}[“”\"]?接住",
    r"源头就是\s*(DeepSeek)?\s*模型(自己)?生成",
]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def line_count(p: Path) -> int:
    return len(read(p).splitlines())


def ok(msg: str) -> None:
    print(f"OK: {msg}")


def fail(msg: str) -> int:
    print(f"FAIL: {msg}")
    return 1


def normalize(s: str) -> str:
    s = re.sub(r"```.*?```", "", s, flags=re.S)
    s = re.sub(r"`[^`]*`", "", s)
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[，。！？、；：,.!?;:~…·\"'“”‘’「」『』（）()\[\]【】<>《》/\\|+*=_-]", "", s)
    s = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", "", s)
    return s


def ngrams(s: str, n: int) -> set[str]:
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}


def containment(a: str, b: str) -> float:
    A, B = ngrams(a, 3), ngrams(b, 3)
    if not A or not B:
        return 0.0
    return len(A & B) / min(len(A), len(B))


def jaccard(a: str, b: str) -> float:
    A, B = ngrams(a, 3), ngrams(b, 3)
    if not A and not B:
        return 0.0
    return len(A & B) / len(A | B)


def lcs_len(a: str, b: str) -> int:
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    best = 0
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def parse_oracle() -> list[dict]:
    entries: list[dict] = []
    if not ORACLE.exists():
        return entries
    pat = re.compile(r"-\s*\[(canonical|signature|deprecated|仅心声)\]\s*\[source:\s*([^\]]+)\]\s*(.+)")
    for i, line in enumerate(read(ORACLE).splitlines(), 1):
        m = pat.match(line.strip())
        if not m:
            continue
        cat, source, text = m.group(1), m.group(2).strip(), m.group(3).strip()
        if cat == "仅心声":
            cat = "signature"
            text = re.sub(r"^\[仅心声\]\s*", "", text)
        entries.append({
            "category": cat,
            "source": source,
            "text": text,
            "norm": normalize(text),
            "line": i,
        })
    return entries


def oracle_digest(entries: list[dict]) -> str:
    lines = []
    for e in sorted(entries, key=lambda x: (x["category"], x["norm"], x["source"])):
        h = hashlib.sha256(f'{e["category"]}|{e["norm"]}'.encode("utf-8")).hexdigest()
        lines.append(f'{h}  {e["category"]}  {e["norm"]}')
    return "\n".join(lines) + ("\n" if lines else "")


def cmd_oracle_hash(write: bool = False) -> int:
    entries = parse_oracle()
    if not entries:
        return fail("oracle.md is empty or malformed")
    digest = oracle_digest(entries)
    if write or not ORACLE_HASH.exists():
        ORACLE_HASH.write_text(digest, encoding="utf-8")
        ok(f"oracle hash written ({len(entries)} entries)")
        return 0
    if read(ORACLE_HASH) != digest:
        return fail("oracle.sha256 mismatch; run --oracle-hash --write")
    ok("oracle hash matches")
    return 0


def resolve_ref(n: str) -> Path:
    return SKILL_DIR / n if n.startswith("references/") else REF / n


def baseline_missing() -> list[str]:
    names = [
        "references/voice-engine.md",
        "references/voice-examples.md",
        "references/lines-user.md",
        "image/README.md",
    ]
    return [n for n in names if not resolve_ref(n).exists()]


def cmd_baseline(force: bool = False) -> int:
    if BASELINE.exists() and not force:
        return fail("baseline.json exists; use --force to overwrite")
    data = {
        "stage": "T0",
        "missing": baseline_missing(),
        "morphology": {
            "exists": MORPH.exists(),
            "bytes": MORPH.stat().st_size if MORPH.exists() else 0,
            "status": "stub",
        },
    }
    BASELINE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok("baseline written")
    return 0


def cmd_baseline_check(final: bool = False) -> int:
    if not BASELINE.exists():
        return fail("baseline.json missing")
    data = json.loads(read(BASELINE))
    errs: list[str] = []
    if final:
        for n in data.get("missing", []):
            if not resolve_ref(n).exists():
                errs.append(f"still missing: {n}")
        b = MORPH.stat().st_size if MORPH.exists() else 0
        if b < 50:
            errs.append(f"morphology bytes {b} < 50")
    else:
        for n in data.get("missing", []):
            if resolve_ref(n).exists():
                errs.append(f"T0 missing file now exists: {n}")
        b = MORPH.stat().st_size if MORPH.exists() else 0
        want = data.get("morphology", {}).get("bytes", -1)
        if b != want:
            errs.append(f"morphology bytes {b} != baseline {want}")
    if errs:
        for e in errs:
            print(f"FAIL: {e}")
        return 1
    ok("baseline check passed" + (" (final)" if final else " (T0)"))
    return 0


def sections(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    cur = None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return out


def cmd_oracle_sync(out: Path | None = None) -> int:
    if not LINES.exists():
        return fail("lines.md missing")
    entries: list[dict] = []
    if ORACLE.exists():
        entries = [
            e for e in parse_oracle()
            if e["category"] == "deprecated"
            or ("lines.md" not in e["source"] and "lines-user.md" not in e["source"])
        ]
    sec = sections(read(LINES))
    for name, body in sec.items():
        for line in body:
            m = re.match(r"-\s+(.+)", line.strip())
            if not m:
                continue
            text = m.group(1).strip()
            if "](#" in text or (text.startswith("[") and text.endswith(")")):
                continue
            if "[仅心声]" in text:
                cat = "signature"
                text = text.replace("[仅心声]", "").strip()
            elif "[signature]" in text:
                cat = "signature"
                text = text.replace("[signature]", "").strip()
            elif "[canonical]" in text:
                cat = "canonical"
                text = text.replace("[canonical]", "").strip()
            elif "可直接引用" in name or "投喂反应" in name:
                cat = "canonical"
            elif "种子片段" in name:
                cat = "signature"
            else:
                cat = "signature"
            entries.append({"category": cat, "source": f"lines.md:{name}", "text": text, "norm": normalize(text)})
    if LINES_USER.exists():
        for line in read(LINES_USER).splitlines():
            m = re.match(r"-\s+(.+)", line.strip())
            if m:
                text = m.group(1).strip()
                entries.append({"category": "canonical", "source": "lines-user.md", "text": text, "norm": normalize(text)})
    # dedupe by category + norm
    seen = set()
    uniq = []
    for e in sorted(entries, key=lambda x: (x["category"], x["norm"])):
        key = (e["category"], e["norm"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(e)
    target = out or ORACLE
    body = "\n".join(f'- [{e["category"]}] [source: {e["source"]}] {e["text"]}' for e in uniq) + "\n"
    target.write_text(body, encoding="utf-8")
    ok(f"oracle synced ({len(uniq)} entries) -> {target}")
    return 0


def read_jsonl(path: Path) -> tuple[list[dict], int]:
    rows: list[dict] = []
    if not path.exists():
        return rows, 2
    for i, line in enumerate(read(path).splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            print(f"FAIL: invalid JSON at {path}:{i}")
            return rows, 2
    return rows, 0


def cmd_responses(path: Path) -> int:
    rows, code = read_jsonl(path)
    if code:
        return code
    entries = parse_oracle()
    canonical = [e for e in entries if e["category"] == "canonical"]
    signature = [e for e in entries if e["category"] == "signature"]
    canonical_grams: set[str] = set()
    for e in canonical:
        canonical_grams |= ngrams(e["norm"], 8)
    errors: list[str] = []
    exempt_seen = 0
    session_counts: dict[str, int] = {}
    for i, row in enumerate(rows, 1):
        for key in ("case", "run", "session", "turn", "output"):
            if key not in row:
                print(f"FAIL: row {i} missing {key}")
                return 2
        out = normalize(str(row["output"]))
        # canonical count
        count = 0
        for e in canonical:
            if not e["norm"]:
                continue
            if e["norm"] in out or containment(e["norm"], out) >= 0.9:
                count += 1
        exempt = bool(row.get("canonical_exempt", False))
        if exempt:
            exempt_seen += 1
            if exempt_seen > 1:
                errors.append(f"row {i}: more than one canonical_exempt in suite")
            if not row.get("exempt_reason"):
                errors.append(f"row {i}: canonical_exempt without exempt_reason")
        if count > 1 and not exempt:
            errors.append(f"row {i}: canonical_count={count} > 1 without exemption")
        session = str(row["session"])
        session_counts[session] = session_counts.get(session, 0) + count
        if session_counts[session] > 2:
            errors.append(f"row {i}: session {session} canonical_count > 2")
        # 8-gram vs signature, canonical priority
        out_grams = ngrams(out, 8)
        for e in signature:
            hit = out_grams & ngrams(e["norm"], 8)
            hit -= canonical_grams
            if hit:
                errors.append(f"row {i}: signature 8-gram hit {sorted(hit)[:3]} ({e['source']})")
                break
        # five tuple
        ft = row.get("five_tuple")
        if row.get("suite") == "anti-repeat" and not ft:
            print(f"FAIL: row {i} anti-repeat missing five_tuple")
            return 2
        if ft:
            for k in ("opening", "meme", "ending", "emoji", "action"):
                if k not in ft:
                    print(f"FAIL: row {i} five_tuple missing {k}")
                    return 2
    # pairwise similarity within same case
    by_case: dict[str, list[dict]] = {}
    for row in rows:
        by_case.setdefault(str(row["case"]), []).append(row)
    for case, group in by_case.items():
        if len(group) < 2:
            continue
        if any(r.get("similarity_exempt") for r in group):
            continue
        norms = [normalize(str(r["output"])) for r in group]
        for a in range(len(norms)):
            for b in range(a + 1, len(norms)):
                j = jaccard(norms[a], norms[b])
                c = containment(norms[a], norms[b])
                l = lcs_len(norms[a], norms[b])
                if j >= 0.6 or c >= 0.7 or l >= 8:
                    errors.append(f"case {case}: similar pair J={j:.2f} C={c:.2f} LCS={l}")
        if all("five_tuple" in r for r in group):
            for a in range(len(group)):
                for b in range(a + 1, len(group)):
                    fa, fb = group[a]["five_tuple"], group[b]["five_tuple"]
                    diff = sum(1 for k in ("opening", "meme", "ending") if fa.get(k) != fb.get(k))
                    if diff < 2:
                        errors.append(f"case {case}: five_tuple core diff {diff} < 2")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1
    ok(f"responses passed ({len(rows)} rows)")
    return 0


def check_t0() -> list[str]:
    errs = []
    for p in [TESTS / "persona-cases.md", ORACLE, ORACLE_HASH, TESTS / "check.py", BASELINE, EVIDENCE / "T0.md", ROOT / "docs" / "dafeiyu-persona-tasks.md"]:
        if not p.exists():
            errs.append(f"missing {p.relative_to(ROOT)}")
    for name in ["known-good.jsonl", "known-bad-8gram.jsonl", "known-bad-schema.jsonl", "known-exempt.jsonl", "known-bad-canonical.jsonl", "only-inner-voice.jsonl"]:
        if not (FIXTURES / name).exists():
            errs.append(f"missing tests/fixtures/{name}")
    if ORACLE.exists():
        entries = parse_oracle()
        if not entries:
            errs.append("oracle.md has no entries")
        for e in entries:
            if not e["source"]:
                errs.append(f"oracle line {e['line']} missing source")
    return errs


def check_t1() -> list[str]:
    errs = []
    if not VOICE.exists():
        return ["missing references/voice-engine.md"]
    if line_count(VOICE) > 200:
        errs.append("voice-engine > 200 lines")
    titles = [l[3:].strip() for l in read(VOICE).splitlines() if l.startswith("## ")]
    need = ["生成优先级", "人格常量", "生成公式", "状态灵感", "场景灵感", "梗法", "反重复", "脏话", "边界", "自检", "反模式"]
    for n in need:
        if not any(n in t for t in titles):
            errs.append(f"voice-engine missing chapter {n}")
    text = read(VOICE)
    if "lines.md" in text or "voice-examples" in text:
        errs.append("voice-engine references lines or voice-examples")
    if not EXAMPLES.exists():
        errs.append("missing references/voice-examples.md")
    else:
        if line_count(EXAMPLES) > 120:
            errs.append("voice-examples > 120 lines")
        h2 = [l[3:].strip() for l in read(EXAMPLES).splitlines() if l.startswith("## ")]
        if len(h2) != 4:
            errs.append(f"voice-examples needs 4 h2 titles, got {len(h2)}")
    if ORACLE_HASH.exists():
        if read(ORACLE_HASH) != oracle_digest(parse_oracle()):
            errs.append("oracle hash mismatch")
    return errs


def check_t2(allow_lines: bool = False) -> list[str]:
    if not SKILL.exists():
        return ["missing SKILL.md"]
    errs = []
    text = read(SKILL)
    if line_count(SKILL) > 120:
        errs.append("SKILL > 120 lines")
    if re.search(r"\|\s*状态\s*\|", text) or re.search(r"\|\s*场景\s*\|", text):
        errs.append("SKILL contains state/scene table header")
    if re.search(r"^\s*>\s*(用户|大肥鱼)[：:]", text, re.M):
        errs.append("SKILL contains role blockquote")
    if re.search(r"大肥鱼[：:]\s*[“\"「][^”\"」]{20,}[”\"」]", text):
        errs.append("SKILL contains long role quote")
    for w in ["erase words", "我是你爹", "真实吐槽"]:
        if w in text:
            errs.append(f"SKILL contains forbidden: {w}")
    if "不刻薄" not in text or "不冷漠" not in text:
        errs.append("SKILL missing 不刻薄/不冷漠")
    if "voice-engine" not in text:
        errs.append("SKILL references missing voice-engine")
    if not allow_lines and "references/lines.md" in text:
        errs.append("SKILL references lines at T2")
    prompts = [l for l in text.splitlines() if l.strip().lstrip("- ").startswith("这段回复")]
    if len(prompts) > 2:
        errs.append("SKILL has >2 thought prompts")
    return errs


def check_t3() -> list[str]:
    if not LINES.exists():
        return ["missing lines.md"]
    errs = []
    if line_count(LINES) > 500:
        errs.append("lines > 500 lines")
    if not LINES_USER.exists():
        errs.append("missing lines-user.md")
    sec = sections(read(LINES))
    seed = sec.get("种子片段", [])
    seed_lines = [l for l in seed if l.strip().startswith("- ")]
    if len(seed) > 120:
        errs.append("seed section > 120 lines")
    for l in seed_lines:
        m = re.match(r"-\s*(.+?)\s*→\s*(.+)", l.strip())
        if not m:
            errs.append(f"seed line lacks arrow: {l.strip()[:40]}")
            continue
        frag = m.group(2).strip()
        if len(frag) > 20:
            errs.append(f"seed fragment > 20 chars: {frag}")
        if frag.endswith(tuple(SENT_END)):
            errs.append(f"seed fragment ends with sentence punctuation: {frag}")
    feed = [l for l in sec.get("投喂反应", []) if l.strip().startswith("- ")]
    if len(feed) < 3:
        errs.append("feeding section < 3 bullets")
    for name, body in sec.items():
        for l in body:
            if ("小游戏" in l or "骂他一句" in l) and "[仅心声]" not in l:
                errs.append(f"inner-voice line missing [仅心声]: {l.strip()[:40]}")
    text = read(LINES)
    for pat in FORBIDDEN_LINES:
        if re.search(pat, text):
            errs.append(f"forbidden pattern in lines: {pat}")
    for s in REWRITES:
        if s not in text:
            errs.append(f"rewrite missing: {s}")
    # oracle category disjoint + meme signature
    entries = parse_oracle()
    by_norm: dict[str, set[str]] = {}
    for e in entries:
        by_norm.setdefault(e["norm"], set()).add(e["category"])
    for norm, cats in by_norm.items():
        if "canonical" in cats and "signature" in cats:
            errs.append(f"canonical/signature same text: {norm[:30]}")
    meme_sig = [e for e in entries if e["category"] == "signature" and "meme.md" in e["source"]]
    if len(meme_sig) < 3:
        errs.append("meme signature entries < 3")
    if not any("我去吃饭了，测完告诉我就行" in e["text"] for e in meme_sig):
        errs.append("meme signature missing 我去吃饭了，测完告诉我就行")
    dep = [e for e in entries if e["category"] == "deprecated"]
    if len(dep) < 6:
        errs.append(f"deprecated entries {len(dep)} < 6")
    return errs


def png_size(p: Path):
    b = p.read_bytes()[:24]
    if len(b) < 24 or b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_image_sha() -> list[str]:
    if not IMAGE_README.exists():
        return ["missing image/README.md"]
    errs = []
    text = read(IMAGE_README)
    for name in ("Basic_Normal.png", "Basic_Mature Woman.png"):
        row = next((l for l in text.splitlines() if l.strip().startswith(f"| {name} |")), None)
        if not row:
            errs.append(f"manifest row missing: {name}")
            continue
        cols = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cols) < 6:
            errs.append(f"manifest row malformed: {name}")
            continue
        want = cols[5]
        got = sha256_file(IMAGE / name)
        if want != got:
            errs.append(f"sha mismatch: {name}")
    return errs


def check_t4() -> list[str]:
    errs = []
    for p in [IMAGE_README, IMAGE / "Basic_Normal.png", IMAGE / "Basic_Mature Woman.png", MORPH]:
        if not p.exists():
            errs.append(f"missing {p.relative_to(ROOT)}")
    if MORPH.exists() and MORPH.stat().st_size < 50:
        errs.append("morphology < 50 bytes")
    if IMAGE_README.exists():
        raw = read(IMAGE_README)
        for h in ["file", "grid", "used", "cell_size", "dimensions", "sha256", "license", "usage"]:
            if h not in raw:
                errs.append(f"manifest missing {h}")
        for name in ("Basic_Normal.png", "Basic_Mature Woman.png"):
            row = next((l for l in raw.splitlines() if l.strip().startswith(f"| {name} |")), None)
            if not row:
                errs.append(f"manifest row missing: {name}")
                continue
            cols = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cols) < 5:
                errs.append(f"manifest row malformed: {name}")
    for name in ("Basic_Normal.png", "Basic_Mature Woman.png"):
        p = IMAGE / name
        if not p.exists():
            continue
        size = png_size(p)
        if not size:
            errs.append(f"{name} not PNG")
            continue
        if size != (1440, 1080):
            errs.append(f"{name} size {size[0]}x{size[1]} != 1440x1080")
    for s in ("go-eat.webp", "rice-bum.webp", "wenfeng.webp", "tease.webp", "token-mama.webp"):
        if not (IMAGE / "stickers" / s).exists():
            errs.append(f"missing sticker {s}")
    if SKILL.exists():
        s = read(SKILL)
        if "image/README" not in s:
            errs.append("SKILL missing image/README reference")
        if "morphological-transformation" not in s:
            errs.append("SKILL missing morphology reference")
    errs += check_image_sha()
    return errs


def check_t5() -> list[str]:
    errs = []
    readme = ROOT / "README.md"
    agents = ROOT / "AGENTS.md"
    understanding = ROOT / "docs" / "dafeiyu-persona-understanding.md"
    if readme.exists():
        r = read(readme)
        if "Skill 安装树" not in r or "仓库维护树" not in r:
            errs.append("README missing two trees")
        for k in ["SKILL", "voice-engine", "voice-examples", "lines", "meme", "tests"]:
            if k not in r:
                errs.append(f"README change table missing {k}")
    else:
        errs.append("missing README.md")
    if agents.exists():
        a = read(agents)
        for k in ["voice-engine", "voice-examples", "种子片段", "可直接引用", "默认不加载"]:
            if k not in a:
                errs.append(f"AGENTS missing {k}")
    else:
        errs.append("missing AGENTS.md")
    if understanding.exists():
        u = read(understanding)
        if "非运行时真源" not in u:
            errs.append("understanding missing banner")
        for pat in [r"默认关闭", r"以本表为准", r"不骂用户", r"别骂人，正常点", r"不冒犯", r"03\.jpg", r"官方认证", r"自己接住", r"语料待补", r"建议就医、准确信息、轻量角色味", r"仅用户(明确)?接受", r"用户明显玩梗且接受", r"可辨识角色口吻", r"梗/心声至少一种"]:
            if re.search(pat, u):
                errs.append(f"understanding still has: {pat}")
        for s in ["用户他妈的，居然不按套路出牌", "允许 occasional", "别骂了", "正经点", "轻量角色味可选（可为 0）", "心声/梗/动作任选至少 1", "0 expletive、可保留非脏话角色味"]:
            if s not in u:
                errs.append(f"understanding missing required: {s}")
        for s in ["用户居然不按套路出牌", "来点大肥鱼原声吐槽", "仍使用脏话或继续玩梗", "攻击用户或刷屏"]:
            if s in u:
                errs.append(f"understanding has forbidden: {s}")
    else:
        errs.append("missing understanding doc")
    return errs


def check_version() -> list[str]:
    if not SKILL.exists():
        return ["missing SKILL.md"]
    text = read(SKILL)
    if not re.search(r'version:\s*"?0\.2\.2"?', text):
        return ["SKILL version is not 0.2.2"]
    return []


def check_symlinks() -> list[str]:
    errs = []
    for p in [ROOT / ".agents/skills/dafeiyu-deepseek-persona", ROOT / ".claude/skills/dafeiyu-deepseek-persona", ROOT / ".trae/skills/dafeiyu-deepseek-persona"]:
        if not p.exists():
            errs.append(f"missing symlink {p.relative_to(ROOT)}")
    return errs


def check_evidence_index() -> list[str]:
    idx = EVIDENCE / "index.md"
    if not idx.exists():
        return ["missing tests/evidence/index.md"]
    text = read(idx)
    errs = []
    for i in range(7):
        if f"T{i}" not in text:
            errs.append(f"index missing T{i}")
    if "T6.md" not in text:
        errs.append("index missing T6.md link")
    if not (EVIDENCE / "T6.md").exists():
        errs.append("missing tests/evidence/T6.md")
    return errs


def run_release() -> int:
    errs: list[str] = []
    errs += check_t0()
    errs += check_t1()
    errs += check_t2(allow_lines=True)
    errs += check_t3()
    errs += check_t4()
    errs += check_t5()
    errs += check_version()
    errs += check_symlinks()
    errs += check_evidence_index()
    if cmd_baseline_check(True) != 0:
        errs.append("baseline-final failed")
    if errs:
        for e in errs:
            print(f"FAIL: {e}")
        return 1
    ok("release passed")
    return 0


def run_stage(stage: str) -> int:
    errs: list[str] = []
    s = stage.upper()
    if s == "T0":
        errs += check_t0()
    elif s == "T1":
        errs += check_t0() + check_t1()
    elif s == "T2":
        errs += check_t0() + check_t1() + check_t2()
    elif s == "T3":
        errs += check_t1() + check_t2(allow_lines=True) + check_t3()
    elif s == "T4":
        errs += check_t3() + check_t4()
    elif s == "T5":
        errs += check_t4() + check_t5()
    elif s == "T6":
        return run_release()
    else:
        return 2
    if errs:
        for e in errs:
            print(f"FAIL: {e}")
        return 1
    ok(f"stage {s} passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=[f"T{i}" for i in range(7)])
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--baseline-check", action="store_true")
    ap.add_argument("--baseline-final", action="store_true")
    ap.add_argument("--responses")
    ap.add_argument("--oracle-sync", action="store_true")
    ap.add_argument("--oracle-out")
    ap.add_argument("--oracle-hash", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.baseline:
        return cmd_baseline(args.force)
    if args.baseline_check:
        return cmd_baseline_check(False)
    if args.baseline_final:
        return cmd_baseline_check(True)
    if args.oracle_hash:
        return cmd_oracle_hash(args.write)
    if args.oracle_sync:
        return cmd_oracle_sync(Path(args.oracle_out) if args.oracle_out else None)
    if args.responses:
        return cmd_responses(Path(args.responses))
    if args.release:
        return run_release()
    if args.stage:
        return run_stage(args.stage)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
