"""korean.py - Korean word lists and helpers shared by the yt-* tools.

Not part of upstream. Everything here is a rule of thumb: the lists are hand-written and nothing is
calibrated against real Korean videos. Text without Hangul is never affected.
"""
import re

HANGUL = "가-힣"
KOREAN_SHARE = 0.3          # Hangul share of all letters from which a text is treated as Korean
MIN_STEM = 2                # never strip a particle down to a single syllable
RESTART_WORDS = 3           # same first words = a second take (Korean packs more into each word)

_NOT_IN_WORD = f"(?<![{HANGUL}])"
_PARTICLES = ("입니다", "이라는", "에서는", "으로는", "에게서", "이에요", "까지", "부터", "에서", "에게", "으로",
              "라는", "처럼", "보다", "마다", "이나", "은", "는", "이", "가", "을", "를", "의", "에", "도",
              "만", "로", "와", "과", "들")
_UNITS = ("퍼센트|프로|초|분|시간|일|주일|주|개월|달|년|만\\s?원|억\\s?원|천\\s?원|원|만|억|천|명|개|가지|번|배|"
          "회|편|위|살|단계|곳|줄")
_COUNTERS = "가지|개월|개|달|명|배|편|주|시간|단계|곳|줄|살"

CONCRETE = re.compile(rf"\d[\d,.]*\s?(?:%|{_UNITS})?|"
                      rf"{_NOT_IN_WORD}(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열)\s?(?:{_COUNTERS})(?![{HANGUL}]{{3}})")
YOU = re.compile(rf"{_NOT_IN_WORD}(?:당신|여러분|본인|너(?:는|를|의|도|희)|네가|니가)|"
                 r"(?<!안녕하)(?:세요|십시오)|(?:나요|까요|습니까)\s*\??|지\s?마(?:라)?(?=[\s.!?]|$)")
STAKE = re.compile(r"잃|손해|낭비|포기|실패|망하|망한|망했|위험|후회|멈추|멈춰|멈췄|절대|죽|떨어지|떨어졌|놓치|날리|날렸|"
                   r"그만|(?:기|늦기)\s?전에|지\s?마")
CURIOSITY = re.compile(r"왜|어떻게|무엇|뭘까|뭐가|이유|비밀|정체|하지만|그런데|근데|아무도|대부분|거의|의외로|"
                       r"차이|전까지|아닙니다|아니라")
CLOSED = re.compile(r"왜냐하면|그래서|덕분에|때문입니다|때문이에요")
QUESTION_END = re.compile(r"(?:까|까요|나요|가요|는가|은가)\s*$")
VERB_END = re.compile(r"(?:다|요|죠|까|는데|하고|해서|지만|면서)$")

FILLER = {"안녕하세요", "반갑습니다", "오늘", "영상", "구독", "좋아요", "채널", "그냥", "진짜", "정말", "사실",
          "일단", "약간", "이제", "뭔가", "되게", "너무"}
VAGUE = ("역대급", "대박", "충격", "최고", "최강", "엄청", "어마어마", "놀라운", "미친", "완벽", "꿀팁", "레전드",
         "혁명", "혁신", "소름", "끝판왕", "모든")
STOP = {"이", "그", "저", "것", "수", "나", "내", "제", "저는", "나는", "왜", "이것", "그것", "우리", "그리고",
        "그래서", "하지만", "그런데", "여기", "거기", "이렇게", "그렇게", "어떻게", "하는", "있는", "없는", "되는",
        "그냥", "이제", "다시", "지금", "정말", "진짜", "오늘", "영상"}

_SEP = r"[\s,.\-…~!?]"
FILLER_ONLY = re.compile(rf"^{_SEP}*(?:(?:음+|어+|아+|으+|그+|저+|저기|뭐|뭐지|뭐랄까|이제|약간|그러니까|그니까|"
                         rf"그래서|일단|막|자|잠깐만요?|잠시만요?)(?:{_SEP}+|$))+$")


def has_korean(text):
    return re.search(f"[{HANGUL}]", text) is not None


def is_korean(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("가" <= c <= "힣" for c in letters) / len(letters) >= KOREAN_SHARE


def patterns(formula, text):
    """A hook formula's patterns for this text; the Korean ones only apply to text with Hangul."""
    return formula["match"] + (formula.get("match_ko", []) if has_korean(text) else [])


def stem(word):
    """Drop one trailing particle: 자동화를 -> 자동화. Words without Hangul come back unchanged."""
    if not has_korean(word): return word
    for p in _PARTICLES:
        if word.endswith(p) and len(word) - len(p) >= MIN_STEM: return word[:-len(p)]
    return word


def is_vague(word): return word.startswith(VAGUE)


def syllables(text):
    """Spoken length: Hangul syllables and digits count one each, a Latin word counts two."""
    return len(re.findall(rf"[{HANGUL}\d]", text)) + 2 * len(re.findall(r"[A-Za-z]+", text))


def display_width(text):
    """Width in Latin characters. Hangul is drawn about twice as wide (an estimate, not a YouTube rule)."""
    return sum(2 if "가" <= c <= "힣" else 1 for c in text)


def clip(text, width):
    """The leading part of text that fits in width."""
    used = 0
    for i, c in enumerate(text):
        used += display_width(c)
        if used > width: return text[:i]
    return text


def shared_words(left, right):
    """Korean words two texts share, also inside compounds: 유튜브자동화 and 자동화."""
    def same(a, b):
        if a == b: return True
        if not (has_korean(a) and has_korean(b)) or a[0].isdigit() or b[0].isdigit(): return False
        return min(len(a), len(b)) >= MIN_STEM and (a in b or b in a)
    return {b for a in left for b in right if same(a, b)}


def topic_words(text):
    found = (w for w in re.findall(f"[{HANGUL}]{{2,}}", text) if not VERB_END.search(w))
    return {s for s in map(stem, found) if s not in STOP and s not in FILLER}
