"""Prompts. All models in the paper received exactly these user messages.

The instruction sentences are in Chinese for every question, including English ones.
Keep them unchanged to reproduce the paper's scores.
"""
import re
import string

LETTERS = string.ascii_uppercase[:26]

_RE_OPT_PREFIX = re.compile(r"^\s*([A-J])\s*[\.\):：]\s*")
_NUM_PREFIX = re.compile(r"^\s*(\d+)[\.\)、]\s*")


def normalize_options(options):
    """Rewrite options as "A. text". Existing letters are kept; numeric labels become letters."""
    out = []
    for i, opt in enumerate(options):
        body = opt.strip()
        if _RE_OPT_PREFIX.match(body):
            body = _RE_OPT_PREFIX.sub("", body).strip()
        elif _NUM_PREFIX.match(body):
            body = _NUM_PREFIX.sub("", body).strip()
        out.append("%s. %s" % (LETTERS[i], body))
    return out


def build_prompt(rec):
    """Answer-only prompt: option letters only, or the final number only."""
    q = rec["question"].strip()
    opts = rec.get("options")
    if rec["qtype"] in ("single", "multi") and opts:
        opts = normalize_options(opts)
        n = len(opts)
        if rec["qtype"] == "single":
            tail = "请只回答一个选项字母（%s 之一），不要解释。" % "/".join(LETTERS[:n])
        else:
            tail = ("本题为多选，可能有多个正确选项。请只回答选项字母，"
                    "用逗号分隔，例如 A,C，不要解释。")
        return q + "\n\n" + "\n".join(opts) + "\n\n" + tail
    if rec["qtype"] == "calc":
        s = q
        if rec.get("hint"):
            s += "\n\n提示：" + rec["hint"]
        return s + ("\n\n请给出数值结果，只输出最终数值（不要单位、不要解释）。"
                    "若题目要求保留位数，按题目要求保留。")
    return q


TAIL_STEP = "请先简要分析，最后一行写“答案：”加结果。"
_TAILS = [re.compile(r"请只回答选项字母.*$", re.S), re.compile(r"请只回答一个选项字母.*$", re.S),
          re.compile(r"请给出数值结果，只输出最终数值.*$", re.S)]


def build_step_prompt(rec):
    """Step-by-step prompt: a short derivation, then a final line "答案：<result>"."""
    p = build_prompt(rec)
    for t in _TAILS:
        p = t.sub("", p)
    p = p.rstrip()
    if rec["qtype"] == "multi":
        p += "答案写选项字母并用逗号分隔，例如 A,C。"
    elif rec["qtype"] == "calc":
        p += "\n\n答案只写数值（不要单位）。"
    return p + TAIL_STEP
