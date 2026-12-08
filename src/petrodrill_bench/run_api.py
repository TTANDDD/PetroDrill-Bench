"""Generate predictions through an OpenAI-compatible Chat Completions endpoint.

    export OPENAI_BASE_URL=https://your-endpoint/v1
    export OPENAI_API_KEY=...
    python -m petrodrill_bench.run_api --model your-model --out results/your-model [--subset shared]

Uses the same prompts as run_vllm.py, temperature 0 and max_tokens 64 (answer-only) or
4,096 (step-by-step). The paper ran the teacher this way on the 8,556-question shared
subset with thinking disabled; pass provider-specific options with --extra-body, for
example --extra-body '{"thinking": {"type": "disabled"}}'.

The output file is appended to, so an interrupted run resumes where it stopped.
"""
import argparse
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .loaders import load_all, read_split
from .prompts import build_prompt, build_step_prompt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["answer", "step"], default="answer")
    ap.add_argument("--subset", choices=["all", "shared"], default="all")
    ap.add_argument("--max-tokens", type=int, default=None, help="default 64 (answer) or 4096 (step)")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--extra-body", default=None, help="JSON object passed as extra_body")
    ap.add_argument("--data-root", default=None)
    a = ap.parse_args(argv)

    from openai import OpenAI
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL"), api_key=os.environ.get("OPENAI_API_KEY"))
    extra = json.loads(a.extra_body) if a.extra_body else None

    records = load_all(a.data_root)
    if a.mode == "step":
        keep = set(read_split("step_by_step"))
        build, max_tokens, fname = build_step_prompt, a.max_tokens or 4096, "preds_step.jsonl"
    else:
        keep = set(read_split("shared")) if a.subset == "shared" else None
        build, max_tokens, fname = build_prompt, a.max_tokens or 64, "preds.jsonl"
    if keep is not None:
        records = [r for r in records if r["uid"] in keep]

    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, fname)
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            done = {json.loads(line)["uid"] for line in f if line.strip()}
    todo = [r for r in records if r["uid"] not in done]
    print("%d questions, %d already done, %d to run" % (len(records), len(done), len(todo)))

    def one(r):
        for attempt in range(6):
            try:
                resp = client.chat.completions.create(
                    model=a.model, messages=[{"role": "user", "content": build(r)}],
                    temperature=0.0, max_tokens=max_tokens, extra_body=extra)
                return r, resp.choices[0].message.content or ""
            except Exception:  # retry transient API errors with backoff
                if attempt == 5:
                    raise
                time.sleep(2 ** attempt)

    lock = threading.Lock()
    with ThreadPoolExecutor(a.threads) as ex, open(path, "a", encoding="utf-8") as f:
        futs = [ex.submit(one, r) for r in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                r, text = fu.result()
            except Exception as e:
                print("failed:", repr(e)[:200])
                continue
            with lock:
                f.write(json.dumps({"uid": r["uid"], "bench": r["bench"], "qtype": r["qtype"],
                                    "pred": text}, ensure_ascii=False) + "\n")
                f.flush()
            if i % 500 == 0:
                print(i, "/", len(todo))
    print("wrote", path)


if __name__ == "__main__":
    main()
