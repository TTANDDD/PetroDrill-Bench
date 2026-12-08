"""Generate predictions with vLLM using the paper's settings.

    python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b
    python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b --mode step

Settings used in the paper: bfloat16, greedy decoding (temperature 0), the model's chat
template with thinking disabled, at most 32 new tokens for answer-only prompts and 4,096
for step-by-step prompts, max_model_len 8192.

Writes <out>/preds.jsonl (answer-only, all 44,898 questions) or <out>/preds_step.jsonl
(step-by-step, the 2,660 calculation questions). Score them with petrodrill_bench.score.
"""
import argparse
import json
import os
import time

from .loaders import load_all, read_split
from .prompts import build_prompt, build_step_prompt


def chat_prompts(tok, texts):
    out = []
    for t in texts:
        msgs = [{"role": "user", "content": t}]
        try:
            out.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                               enable_thinking=False))
        except TypeError:  # templates without a thinking switch
            out.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="Hugging Face id or local directory")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--mode", choices=["answer", "step"], default="answer")
    ap.add_argument("--max-new-tokens", type=int, default=None, help="default 32 (answer) or 4096 (step)")
    ap.add_argument("--tp", type=int, default=1, help="tensor parallel size")
    ap.add_argument("--mem", type=float, default=0.85, help="gpu_memory_utilization")
    ap.add_argument("--data-root", default=None)
    a = ap.parse_args(argv)

    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    records = load_all(a.data_root)
    if a.mode == "step":
        keep = set(read_split("step_by_step"))
        records = [r for r in records if r["uid"] in keep]
        texts = [build_step_prompt(r) for r in records]
        max_new = a.max_new_tokens or 4096
        fname = "preds_step.jsonl"
    else:
        texts = [build_prompt(r) for r in records]
        max_new = a.max_new_tokens or 32
        fname = "preds.jsonl"

    from transformers import AutoConfig

    tok = AutoTokenizer.from_pretrained(a.model)
    # Qwen3.5 checkpoints include a vision tower; the paper loaded the language model only
    text_only = "vision_config" in AutoConfig.from_pretrained(a.model).to_dict()
    extra = {"language_model_only": True} if text_only else {}
    llm = LLM(model=a.model, dtype="bfloat16", gpu_memory_utilization=a.mem, max_model_len=8192,
              max_num_seqs=256, tensor_parallel_size=a.tp, seed=0, enable_prefix_caching=True, **extra)
    stop = [i for i in tok.convert_tokens_to_ids(["<|im_end|>", "<|endoftext|>", "<|eot_id|>"])
            if i is not None and i != tok.unk_token_id]
    sp = SamplingParams(temperature=0.0, max_tokens=max_new, stop_token_ids=stop)

    t0 = time.time()
    outs = llm.generate(chat_prompts(tok, texts), sp, use_tqdm=True)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, fname)
    with open(path, "w", encoding="utf-8") as f:
        for r, o in zip(records, outs):
            f.write(json.dumps({"uid": r["uid"], "bench": r["bench"], "qtype": r["qtype"],
                                "pred": o.outputs[0].text}, ensure_ascii=False) + "\n")
    print("wrote %d predictions to %s in %.0f s" % (len(records), path, time.time() - t0))


if __name__ == "__main__":
    main()
