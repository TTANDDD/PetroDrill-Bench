"""Unit tests for scoring. They need no downloaded data."""
from petrodrill_bench.judge import extract_letters, judge, judge_step, parse_number
from petrodrill_bench.prompts import build_prompt, build_step_prompt, normalize_options

SC = {"qtype": "single", "options": ["A. x", "B. y", "C. z", "D. w"], "answer": "B"}
MC = {"qtype": "multi", "options": ["A. x", "B. y", "C. z", "D. w"], "answer": "A,C"}
FE = {"qtype": "single", "options": ["x", "y", "z", "w"], "answer": 2}
CALC = {"qtype": "calc", "options": None, "answer": "14.29"}


def test_single_choice():
    assert judge(SC, "B")
    assert judge(SC, "答案：B")
    assert judge(SC, "\\boxed{B}")
    assert not judge(SC, "C")
    assert not judge(SC, "")


def test_formationeval_index_answer():
    assert judge(FE, "C")
    assert not judge(FE, "B")


def test_multiple_choice_needs_exact_set():
    assert judge(MC, "A,C")
    assert judge(MC, "C, A")
    assert not judge(MC, "A")
    assert not judge(MC, "A,B,C")


def test_calculation_relative_tolerance():
    assert judge(CALC, "14.29")
    assert judge(CALC, "14.4")        # 0.77% off
    assert not judge(CALC, "15.0")    # 5.0% off
    assert judge(CALC, "result 1,4.29")  # commas are removed before parsing
    assert not judge(CALC, "no number")


def test_letter_extraction_fallback():
    assert extract_letters("I think the answer is D here", 4) == {3}
    assert extract_letters("E", 4) == set()


def test_step_by_step_reads_last_answer_line():
    rec = {"qtype": "calc", "options": None, "answer": "1.2e5"}
    assert judge_step(rec, "步骤……\n答案：1.2×10^5")
    assert judge_step(rec, "steps\nAnswer: 1.2 \\times 10^{5}")
    assert not judge_step(rec, "答案：1.2×10^4")
    assert parse_number("3.0×10⁻²") == 0.03


def test_prompts():
    assert normalize_options(["1. a", "B) b", "c"]) == ["A. a", "B. b", "C. c"]
    p = build_prompt(dict(SC, question="Q?"))
    assert p.startswith("Q?\n\nA. x") and p.endswith("请只回答一个选项字母（A/B/C/D 之一），不要解释。")
    s = build_step_prompt(dict(CALC, question="Q?", hint="h"))
    assert s == "Q?\n\n提示：h\n\n答案只写数值（不要单位）。请先简要分析，最后一行写“答案：”加结果。"
