"""Download the three test sets at the exact revisions used in the paper.

    python -m petrodrill_bench.prepare --data-root data
    python -m petrodrill_bench.prepare --data-root data --check

This repository does not redistribute the test questions. The files are fetched from
their original Hugging Face repositories at pinned commits and checked against
checksums.txt:

    PetroBench     my2000cup/PetroBench          rev 7a9512c   MIT
    FormationEval  AlmazErmilov/FormationEval    rev 6abfc9f   see the dataset card
    SuperGPQA      m-a-p/SuperGPQA               rev 4430d44   ODC-BY

Only the 114 PetroBench topic files (domain_*.jsonl) are used. The SuperGPQA petroleum
subset is the 112 questions whose field is "Petroleum and Natural Gas Engineering",
written to supergpqa/supergpqa_petroleum.jsonl in source order.

Set HF_ENDPOINT (for example https://hf-mirror.com) to use a mirror.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request

HF = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")

SOURCES = {
    "petrobench": ("my2000cup/PetroBench", "7a9512c67550b069cff25aa566954666a5d9e71f"),
    "formationeval": ("AlmazErmilov/FormationEval", "6abfc9f762486622737bd88307e62895c7633a90"),
    "supergpqa": ("m-a-p/SuperGPQA", "4430d4458112c7d4497fdcf94d7cc223313d6acf"),
}
SUPERGPQA_FIELD = "Petroleum and Natural Gas Engineering"
_HERE = os.path.dirname(os.path.abspath(__file__))


def read_checksums():
    out = {}
    with open(os.path.join(_HERE, "checksums.txt"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            sha, size, path = line.split(None, 2)
            out[path.strip()] = (sha, int(size))
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def url(source, path_in_repo):
    repo, rev = SOURCES[source]
    return "%s/datasets/%s/resolve/%s/%s" % (HF, repo, rev, path_in_repo)


def fetch(u, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    req = urllib.request.Request(u, headers={"User-Agent": "petrodrill-bench"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(tmp, dest)


def extract_supergpqa(all_path, dest):
    n = 0
    with open(all_path, encoding="utf-8") as fin, open(dest, "w", encoding="utf-8", newline="\n") as fout:
        for line in fin:
            if not line.strip():
                continue
            d = json.loads(line)
            if d.get("field") == SUPERGPQA_FIELD:
                fout.write(json.dumps(d, ensure_ascii=False) + "\n")
                n += 1
    return n


def check(root, sums):
    bad = []
    for rel, (sha, size) in sorted(sums.items()):
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            bad.append((rel, "missing"))
        elif os.path.getsize(p) != size or sha256(p) != sha:
            bad.append((rel, "checksum mismatch"))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default="data")
    ap.add_argument("--check", action="store_true", help="only verify existing files")
    a = ap.parse_args(argv)
    root = a.data_root
    sums = read_checksums()

    if not a.check:
        for rel in sorted(sums):
            p = os.path.join(root, rel)
            if os.path.exists(p) and sha256(p) == sums[rel][0]:
                continue
            if rel.startswith("petrobench/"):
                fetch(url("petrobench", rel[len("petrobench/"):]), p)
            elif rel.startswith("formationeval/"):
                fetch(url("formationeval", os.path.basename(rel)), p)
        sg = os.path.join(root, "supergpqa", "supergpqa_petroleum.jsonl")
        if not (os.path.exists(sg) and sha256(sg) == sums["supergpqa/supergpqa_petroleum.jsonl"][0]):
            with tempfile.TemporaryDirectory() as td:
                full = os.path.join(td, "SuperGPQA-all.jsonl")
                fetch(url("supergpqa", "SuperGPQA-all.jsonl"), full)
                os.makedirs(os.path.dirname(sg), exist_ok=True)
                print("SuperGPQA petroleum subset: %d questions" % extract_supergpqa(full, sg))

    bad = check(root, sums)
    if bad:
        for rel, why in bad:
            print("%s: %s" % (why, rel))
        print("%d of %d files failed the check" % (len(bad), len(sums)))
        sys.exit(1)
    print("all %d files match the paper's revisions (%s)" % (len(sums), os.path.abspath(root)))


if __name__ == "__main__":
    main()
