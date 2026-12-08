"""Answer extraction and scoring.

Single choice: the extracted letter must equal the reference letter.
Multiple choice: the extracted letter set must equal the reference set exactly.
Calculation: correct when |pred - ref| / max(|ref|, 1e-12) <= 0.01.

judge() is the answer-only scorer used for the 8 columns. judge_step() scores the
step-by-step responses: it reads the text after the last "答案:"/"Answer:" line and
understands scientific notation such as "1.2×10^5".
"""
import re
import string

LETTERS = string.ascii_uppercase[:26]

_RE_BOXED = re.compile(r"\\boxed\{([^}]*)\}")
_RE_ANS_CN = re.compile(r"答案[是为：:\s]*([^\n。；;]*)")


def extract_letters(text, n_options):
    """Option letters in a response, as a set of 0-based indices."""
    if not text:
        return set()
    valid = set(LETTERS[:n_options])
    t = text.strip()

    # 1) \boxed{X}
    m = _RE_BOXED.search(t)
    if m:
        cand = [c for c in re.findall(r"[A-J]", m.group(1).upper()) if c in valid]
        if cand:
            return set(LETTERS.index(c) for c in dict.fromkeys(cand))

    # 2) "答案：B" / "答案是 A,C"
    m = _RE_ANS_CN.search(t)
    if m:
        cand = [c for c in re.findall(r"[A-J]", m.group(1).upper()) if c in valid]
        if cand:
            return set(LETTERS.index(c) for c in dict.fromkeys(cand))

    # 3) a short response that is just letters
    stripped = re.sub(r"[^A-Za-z,，、;；\s]", "", t).strip()
    if len(stripped) <= 12:
        cand = [c for c in re.findall(r"[A-J]", stripped.upper()) if c in valid]
        if cand:
            return set(LETTERS.index(c) for c in dict.fromkeys(cand))

    # 4) fallback: the last standalone valid letter
    cand = [c for c in re.findall(r"\b([A-J])\b", t.upper()) if c in valid]
    if cand:
        return {LETTERS.index(cand[-1])}
    return set()


_RE_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def extract_number(text):
    """The last number in a response (models often write steps before the result)."""
    if not text:
        return None
    t = text.replace(",", "").replace("，", "")
    m = _RE_BOXED.search(t)
    if m:
        nums = _RE_NUM.findall(m.group(1))
        if nums:
            try:
                return float(nums[-1])
            except ValueError:
                pass
    nums = _RE_NUM.findall(t)
    if not nums:
        return None
    try:
        return float(nums[-1])
    except ValueError:
        return None


def _gold_number(ans):
    if isinstance(ans, (int, float)):
        return float(ans)
    nums = _RE_NUM.findall(str(ans).replace(",", ""))
    if not nums:
        return None
    try:
        return float(nums[0])
    except ValueError:
        return None


def _gold_letters(gold, n):
    if isinstance(gold, int):  # FormationEval stores an option index
        return {gold}
    g = str(gold).strip().upper()
    return {LETTERS.index(c) for c in re.findall(r"[A-J]", g) if c in LETTERS[:n]}


def judge(rec, pred_text, rel_tol=0.01):
    """Answer-only scoring. Returns True or False."""
    qt = rec["qtype"]
    if qt in ("single", "multi"):
        n = len(rec.get("options") or [])
        return extract_letters(pred_text, n) == _gold_letters(rec["answer"], n)
    if qt == "calc":
        gv = _gold_number(rec["answer"])
        pv = extract_number(pred_text)
        if gv is None or pv is None:
            return False
        return abs(pv - gv) / max(abs(gv), 1e-12) <= rel_tol
    return False


# ---------- step-by-step responses ----------
_ANS = re.compile(r"(?:答案|Answer|answer)\s*[:：]\s*(.+)")
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_SCI = re.compile(r"(-?\d+(?:\.\d+)?)\s*[×x]\s*10\s*\^?\s*\(?\s*(-?\d+)")


def final_answer(text):
    """Text after the last "答案:" or "Answer:"; the whole response if there is none."""
    m = _ANS.findall(text or "")
    return m[-1].strip() if m else (text or "")


def parse_number(s, last=True):
    """Number parser that also reads 1.2×10^5, 1.2 \\times 10^{5} and superscript exponents."""
    s = str(s).translate(_SUP)
    s = s.replace(",", "").replace("，", "").replace("−", "-").replace("$", "")
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\\(?:times|cdot)", "×", s).replace("*", "×").replace("·", "×")
    m = _SCI.findall(s)
    if m:
        a, e = m[-1] if last else m[0]
        if abs(int(e)) > 300:
            return None
        return float(a) * 10 ** int(e)
    m = _RE_NUM.findall(s)
    if not m:
        return None
    try:
        return float(m[-1] if last else m[0])
    except ValueError:
        return None


def judge_step(rec, pred_text, rel_tol=0.01):
    """Step-by-step scoring for calculation questions."""
    if rec["qtype"] != "calc":
        return judge(rec, final_answer(pred_text), rel_tol)
    g = parse_number(rec["answer"], last=False)
    v = parse_number(final_answer(pred_text))
    return g is not None and v is not None and abs(v - g) <= rel_tol * max(abs(g), 1e-12)
