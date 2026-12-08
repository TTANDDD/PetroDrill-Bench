"""Load the three petroleum test sets into one record format.

Every record is a dict with these keys:

    uid         globally unique id, for example
                "petrobench/zh/domain_11_scq_dataset.jsonl/Q00001"
    bench       "PetroBench-zh", "PetroBench-en", "FormationEval" or "SuperGPQA-petroleum"
    qtype       "single", "multi" or "calc"
    question    question stem without options
    options     list of option strings, or None for calculation questions
    answer      reference answer: option letters (PetroBench, SuperGPQA), an option
                index (FormationEval) or a number string (calculation questions)
    hint        PetroBench calculation hint, if any
    domain, subdomain, difficulty   metadata from the source data

Records come in a fixed order: PetroBench-zh, PetroBench-en, FormationEval and
SuperGPQA-petroleum, each in file order. The uids match those in the split files.
"""
import glob
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_ROOT = os.environ.get("PETRODRILL_BENCH_DATA", os.path.join(os.getcwd(), "data"))

_RE_OPT_SPLIT = re.compile(r"(?:^|\n)\s*([A-J])\s*[\.\)、：:]\s*")


def normalize_options_field(opts):
    """Return options as a list.

    The options field is usually a list, but about 600 Chinese PetroBench items store
    all options in one string. Such strings are split back at "A. ..." / "B. ...".
    """
    if opts is None:
        return None
    if isinstance(opts, list):
        return opts
    if isinstance(opts, str):
        parts = _RE_OPT_SPLIT.split(opts)
        if len(parts) >= 3:
            out = []
            for i in range(1, len(parts), 2):
                body = (parts[i + 1] if i + 1 < len(parts) else "").strip()
                out.append("%s. %s" % (parts[i].upper(), body))
            return out
        return [opts.strip()]
    return None


def _load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _root(data_root):
    return data_root or DEFAULT_DATA_ROOT


def load_petrobench(lang, data_root=None):
    """PetroBench topic files for one language ("zh" or "en")."""
    base = os.path.join(_root(data_root), "petrobench", lang)
    paths = sorted(glob.glob(os.path.join(base, "domain_*.jsonl")))
    if not paths:
        raise FileNotFoundError(
            "no PetroBench files in %s; run: python -m petrodrill_bench.prepare --data-root %s"
            % (base, _root(data_root)))
    rows = []
    for path in paths:
        fn = os.path.basename(path)
        if "_scq_" in fn:
            qtype = "single"
        elif "_mcq_" in fn:
            qtype = "multi"
        elif "_cal_" in fn:
            qtype = "calc"
        else:
            continue
        for it in _load_jsonl(path):
            rows.append({
                # ids restart at Q00001 in every topic file, so the file name is part of the uid
                "uid": "petrobench/%s/%s/%s" % (lang, fn, it.get("id")),
                "bench": "PetroBench-" + lang,
                "qtype": qtype,
                "question": it.get("question", ""),
                "options": normalize_options_field(it.get("options")),
                "answer": it.get("answer", ""),
                "hint": it.get("hint"),
                "domain": it.get("domain"),
                "subdomain": it.get("subdomain"),
                "difficulty": it.get("difficulty"),
            })
    return rows


def load_formationeval(data_root=None):
    path = os.path.join(_root(data_root), "formationeval", "formationeval_v0.1.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [{
        "uid": "formationeval/" + str(it.get("id")),
        "bench": "FormationEval",
        "qtype": "single",
        "question": it.get("question", ""),
        "options": it.get("choices"),
        "answer": it.get("answer_index"),
        "hint": None,
        "domain": ",".join(it.get("domains") or []),
        "subdomain": ",".join(it.get("topics") or []),
        "difficulty": it.get("difficulty"),
    } for it in data]


def load_supergpqa(data_root=None):
    path = os.path.join(_root(data_root), "supergpqa", "supergpqa_petroleum.jsonl")
    return [{
        "uid": "supergpqa/oil/%s" % it.get("uuid"),
        "bench": "SuperGPQA-petroleum",
        "qtype": "single",
        "question": it.get("question", ""),
        "options": it.get("options"),
        "answer": it.get("answer_letter"),
        "hint": None,
        "domain": it.get("field"),
        "subdomain": it.get("subfield"),
        "difficulty": it.get("difficulty"),
    } for it in _load_jsonl(path)]


def load_all(data_root=None):
    """All 44,898 petroleum test questions. 44,857 of them are scored (see excluded_uids)."""
    return (load_petrobench("zh", data_root) + load_petrobench("en", data_root)
            + load_formationeval(data_root) + load_supergpqa(data_root))


def read_split(name):
    """uid list of a split: "excluded", "shared" or "step_by_step"."""
    with open(os.path.join(_HERE, "splits", name + ".txt"), encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def excluded_uids():
    """41 Chinese PetroBench items labelled single-choice whose reference answer is a number."""
    return set(read_split("excluded"))
