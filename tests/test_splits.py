"""Split sizes and, when the data are downloaded, the question counts of the paper."""
import os
from collections import Counter

import pytest

from petrodrill_bench import loaders, prepare

DATA = os.environ.get("PETRODRILL_BENCH_DATA", "data")
HAVE_DATA = os.path.exists(os.path.join(DATA, "petrobench", "zh"))


def test_split_sizes():
    assert len(loaders.read_split("excluded")) == 41
    assert len(loaders.read_split("shared")) == 8556
    assert len(loaders.read_split("step_by_step")) == 2660
    assert len(prepare.read_checksums()) == 116


def test_splits_are_disjoint_where_expected():
    bad = loaders.excluded_uids()
    assert not bad & set(loaders.read_split("shared"))
    assert not bad & set(loaders.read_split("step_by_step"))


@pytest.mark.skipif(not HAVE_DATA, reason="run python -m petrodrill_bench.prepare first")
def test_counts_match_paper():
    rows = loaders.load_all(DATA)
    assert len(rows) == 44898
    uids = {r["uid"] for r in rows}
    assert len(uids) == len(rows)
    for name in ("excluded", "shared", "step_by_step"):
        assert set(loaders.read_split(name)) <= uids
    bad = loaders.excluded_uids()
    c = Counter((r["bench"], r["qtype"]) for r in rows if r["uid"] not in bad)
    assert c == {
        ("PetroBench-zh", "single"): 1859, ("PetroBench-zh", "multi"): 1900,
        ("PetroBench-zh", "calc"): 1900, ("PetroBench-en", "single"): 14740,
        ("PetroBench-en", "multi"): 14907, ("PetroBench-en", "calc"): 8934,
        ("FormationEval", "single"): 505, ("SuperGPQA-petroleum", "single"): 112,
    }
    assert sum(c.values()) == 44857
