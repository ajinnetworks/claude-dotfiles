#!/usr/bin/env python3
"""hookscore.py - score a YouTube hook before you waste a take on it.

Five properties, 0-100 each, and a verdict that is 60% the mean and 40% the weakest one. The
weakest-link weighting is deliberate: a hook with four strong properties and one dead one is a hook
that leaks at the dead one, and averaging hides that.

    python3 hookscore.py hooks.txt            # one hook per line, ranked
    python3 hookscore.py --hook "one line"    # score a single hook
    python3 hookscore.py --json hooks.txt     # machine-readable

WHAT THIS CAN AND CANNOT TELL YOU. Measured against 74 real short-form hooks (first 15 seconds of
auto-captions, top-8 and bottom-8 by views across five channels): it separates deliberately bad
hooks from real ones well, and it separates a creator's own hits from their own misses barely at
all. Treat a low score as a reason to look again, never a high score as a promise.

KOREAN. Korean hooks are scored with the word lists in korean.py. Those were written by hand and are NOT
calibrated against real videos, so use them to rank your own options, not as an absolute grade. Repeating
markers (여러분, ~세요, ~나요) stops adding after two, greeting and subscribe/like filler (안녕하세요,
구독과 좋아요) is penalised, and a run of bare marker words is trimmed as keyword stuffing. Pure English
(no Hangul) scores exactly as upstream.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import korean  # noqa: E402
FORMULAS = json.load(open(os.path.join(HERE, "hooks.json")))["hooks"]

FILLER = {"basically","actually","literally","just","really","very","so","kind","sort","like",
          "guys","hey","welcome","today","video","subscribe","channel"}
VAGUE = {"amazing","incredible","insane","crazy","huge","massive","game","changer","secret",
         "powerful","ultimate","best","revolutionary","mind","blowing","unbelievable"}
CONCRETE = re.compile(r"\b(\d[\d,.]*\s?(%|k|m|x|s|m|h)?|\$\d|\d+\s?(second|minute|hour|day|week|month|year)s?)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|before|stop|never|die|dying|dead)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually)\b", re.I)

def words(t): return re.findall(r"[a-z0-9'%$.가-힣]+", t.lower())

def specificity(t):
    w = words(t)
    if not w: return 0
    ko = korean.is_korean(t)
    nums = len((korean.CONCRETE if ko else CONCRETE).findall(t))
    vague = sum(1 for x in w if x in VAGUE or korean.is_vague(x))
    filler = sum(1 for x in w if x in FILLER or x in korean.FILLER or korean.stem(x) in korean.FILLER)
    s = 34 + nums * 22 - vague * 16 - filler * 5
    # proper nouns that are not sentence-initial read as named things
    s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    if ko: s -= 10 * len(korean.CTA.findall(t))     # greeting / subscribe / like pitch says nothing specific
    return max(0, min(100, s))

def address(t):
    head = " ".join(t.split()[:6])
    n = len(YOU.findall(t)) + len(korean.YOU.findall(t))
    first = 30 if YOU.search(head) or korean.YOU.search(head) else 0
    if korean.is_korean(t):
        n = min(n, 2)                               # repeating 여러분/~세요/~나요 does not keep adding
        cta = len(korean.CTA.findall(t))
        if cta: first = 0
        return max(0, min(100, 26 + n * 20 + first - cta * 10))
    return max(0, min(100, 26 + n * 20 + first))

def stakes(t):
    n = len(STAKE.findall(t)) + len(korean.STAKE.findall(t))
    if korean.is_korean(t): n = min(n, 2)
    concrete = korean.CONCRETE if korean.is_korean(t) else CONCRETE
    return max(0, min(100, 22 + n * 26 + (14 if concrete.search(t) else 0)))

def curiosity(t):
    n = len(CURIOSITY.findall(t)) + len(korean.CURIOSITY.findall(t))
    if korean.is_korean(t): n = min(n, 2)
    q = 18 if t.strip().endswith("?") else 0
    # a hook that resolves itself has no gap left
    closed = -18 if re.search(r"\b(because|so that|which means)\b", t, re.I) or korean.CLOSED.search(t) else 0
    return max(0, min(100, 24 + n * 17 + q + closed))

def korean_brevity(t):
    # the same 4-10 second band as below, at about 300 spoken syllables a minute (an assumption)
    n = korean.syllables(t)
    if 18 <= n <= 48: return 100
    if n < 18: return max(30, round(100 - (18 - n) * 5.5))
    return max(10, round(100 - (n - 48) * 3.5))

def brevity(t):
    if korean.is_korean(t): return korean_brevity(t)
    n = len(words(t))
    if n == 0: return 0
    # 9-24 words is the band a spoken hook lands in at ~150wpm inside 10 seconds
    if 9 <= n <= 24: return 100
    if n < 9:  return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)

PROPS = [("SPECIFICITY", specificity), ("ADDRESS", address), ("STAKES", stakes),
         ("CURIOSITY", curiosity), ("BREVITY", brevity)]

def classify(t):
    best, hits = None, 0
    for f in FORMULAS:
        n = sum(1 for p in korean.patterns(f, t) if re.search(p, t, re.I))
        if n > hits: best, hits = f, n
    return (best["name"] if best else "Unclassified"), hits

def score(t):
    parts = {n: fn(t) for n, fn in PROPS}
    if korean.is_korean(t):
        # A list of bare markers (당신 여러분 본인 왜 절대 1 2 3) is keyword stuffing, not a hook.
        excess = max(0, korean.bare_markers(t) - 3)
        if excess:
            for key in ("SPECIFICITY", "ADDRESS", "STAKES", "CURIOSITY"):
                parts[key] = max(0, parts[key] - 8 * excess)
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    name, hits = classify(t)
    return parts, verdict, name, hits

def band(v): return "STRONG" if v >= 72 else "WORKABLE" if v >= 55 else "WEAK"

def report(t, parts, verdict, name, hits):
    print(f"\n  {t.strip()}")
    print(f"  {'-' * min(72, max(20, len(t.strip())))}")
    for k, v in parts.items():
        print(f"    {k:<12} {v:3d}  {'#' * (v // 5)}")
    print(f"    {'VERDICT':<12} {verdict:3d}  {band(verdict)}")
    print(f"    formula      {name}" + (f"  ({hits} pattern{'s' if hits != 1 else ''} matched)" if hits else "  (no formula matched - that is usually a summary, not a hook)"))
    low = min(parts, key=parts.get)
    fix = FIX_KO if korean.is_korean(t) else FIX
    print(f"    weakest      {low} - {fix[low]}")

FIX = {
 "SPECIFICITY": "swap one adjective for a number, a name or a date",
 "ADDRESS": "say 'you' in the first six words",
 "STAKES": "name what it costs them to keep doing it the current way",
 "CURIOSITY": "cut the half of the sentence that answers itself",
 "BREVITY": "9 to 24 words. Read it out loud and stop where you run out of breath",
}

FIX_KO = {
 "SPECIFICITY": "형용사 하나를 숫자, 이름, 날짜로 바꾸세요",
 "ADDRESS": "앞 여섯 어절 안에서 시청자에게 직접 말하세요 (여러분, ~하세요, ~하나요)",
 "STAKES": "지금 방식을 계속하면 무엇을 잃는지 쓰세요",
 "CURIOSITY": "답까지 말해 버리는 뒷부분을 잘라내세요",
 "BREVITY": "18~48음절로 맞추고, 소리 내어 읽어 숨이 차는 곳에서 끊으세요",
}

def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    if "--hook" in a:
        lines = [a[a.index("--hook") + 1]]
    elif a and os.path.exists(a[0]):
        lines = [l for l in open(a[0]).read().splitlines() if l.strip()]
    else:
        print(__doc__); sys.exit(1 if not a else 0)
    out = []
    for t in lines:
        parts, verdict, name, hits = score(t)
        out.append({"hook": t.strip(), "properties": parts, "verdict": verdict,
                    "band": band(verdict), "formula": name, "matched": hits})
    out.sort(key=lambda r: -r["verdict"])
    if as_json:
        print(json.dumps([{k: v for k, v in r.items() if k != "matched"} for r in out], indent=1)); return
    for r in out:
        report(r["hook"], r["properties"], r["verdict"], r["formula"], r["matched"])
    if len(out) > 1:
        print(f"\n  winner: {out[0]['hook'].strip()}  ({out[0]['verdict']}, {out[0]['band']})\n")

if __name__ == "__main__":
    main()
