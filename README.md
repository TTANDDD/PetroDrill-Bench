[English](README.md) | [简体中文](README_CN.md)

<h1 align="center">PetroDrill-Bench</h1>
<p align="center"><strong>The petroleum engineering evaluation suite of the PetroDrill paper</strong></p>

<p align="center">
  <a href="#citation">📄 Paper</a> ·
  <a href="#download-the-test-sets">💾 Test sets</a> ·
  <a href="#evaluation-results">📊 Results</a>
</p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a></p>

PetroDrill-Bench scores language models on **44,857 petroleum engineering questions** from three public test sets, with the prompts, splits and scoring rules used in the paper *PetroDrill adapts small language models to petroleum engineering with synthetic textbook exercises*. Rescoring the paper's saved predictions with this package reproduces all petroleum scores in its Table 4, the shared-question comparison with the teacher and the step-by-step calculation scores.

| Test set | Language | Question types (scored) | Scored |
|---|---|---|---:|
| [PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench)-zh | Chinese | single-choice 1,859, multiple-choice 1,900, calculation 1,900 | 5,659 |
| [PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench)-en | English | single-choice 14,740, multiple-choice 14,907, calculation 8,934 | 38,581 |
| [FormationEval](https://huggingface.co/datasets/AlmazErmilov/FormationEval) v0.1 | English | single-choice 505 | 505 |
| [SuperGPQA](https://huggingface.co/datasets/m-a-p/SuperGPQA) petroleum subset | English | single-choice 112 | 112 |
| **Total** | | | **44,857** |

The repository contains code, split lists and checksums only. **It does not redistribute any test question**; the questions are downloaded from their original repositories at pinned revisions. Chinese PetroBench has 1,900 items labelled single-choice, of which 41 have numerical reference answers. They are excluded from scoring (listed in `splits/excluded.txt`).

## 💾 Installation

Python 3.9 or later. Scoring needs no third-party packages.

```bash
git clone https://github.com/TTANDDD/PetroDrill-Bench.git
cd PetroDrill-Bench
python -m pip install -e .            # scoring only
python -m pip install -e ".[vllm]"    # + local inference with vLLM
python -m pip install -e ".[api]"     # + inference through an OpenAI-compatible API
```

## 💾 Download the test sets

```bash
python -m petrodrill_bench.prepare --data-root data
```

This fetches the 114 PetroBench topic files, FormationEval v0.1 and the SuperGPQA file from Hugging Face at the revisions used in the paper, extracts the 112 SuperGPQA questions whose field is *Petroleum and Natural Gas Engineering*, and checks all 116 files against `checksums.txt` (about 67 MB on disk). Set `HF_ENDPOINT=https://hf-mirror.com` to use a mirror. `--check` only verifies existing files.

| Source | Revision | Licence |
|---|---|---|
| [my2000cup/PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench) | `7a9512c` | MIT |
| [AlmazErmilov/FormationEval](https://huggingface.co/datasets/AlmazErmilov/FormationEval) | `6abfc9f` | see the dataset card |
| [m-a-p/SuperGPQA](https://huggingface.co/datasets/m-a-p/SuperGPQA) | `4430d44` | ODC-BY |

## 🚀 Evaluate a model

### 1. Generate predictions

With vLLM, using the paper's settings (bfloat16, greedy decoding, thinking disabled, at most 32 new tokens):

```bash
python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b --data-root data
```

Step-by-step answers for the 2,660 calculation questions (at most 4,096 new tokens):

```bash
python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b --mode step --data-root data
```

Through an OpenAI-compatible endpoint (temperature 0), for example on the 8,556-question shared subset that the paper used for the teacher model:

```bash
export OPENAI_BASE_URL="https://your-api-endpoint/v1"
export OPENAI_API_KEY="your-api-key"
python -m petrodrill_bench.run_api --model your-model --out results/your-model --subset shared --data-root data
```

Any other inference stack works too: build each user message with `petrodrill_bench.prompts.build_prompt(record)` and write one line per question, `{"uid": ..., "pred": "<raw model response>"}`.

### 2. Score

```bash
python -m petrodrill_bench.score --preds results/qwen3.5-9b/preds.jsonl \
    --step results/qwen3.5-9b/preds_step.jsonl --data-root data
```

Add `--subset shared` to score the 8,556 shared questions and `--json scores.json` to save the numbers. A column is reported only when all of its questions have a prediction; otherwise the number of missing questions is printed.

## Scoring rules

- **Single-choice**: the extracted letter must equal the reference letter.
- **Multiple-choice**: the extracted letter set must equal the reference set exactly.
- **Calculation**: correct when |prediction − reference| / |reference| ≤ 1%.
- **Macro average**: the 8 columns (PetroBench zh/en × single, multiple, calculation; FormationEval; SuperGPQA petroleum) weighted equally.
- **Answer-only** is the default: the model gives only the option letters or the final number. **Step-by-step** lets the model write a short derivation and a final line `答案：<result>`; the number on that line is parsed, including scientific notation.

The prompt instructions are in Chinese for all questions, as in the paper. Keep them unchanged for comparable scores.

## Splits

| File | Questions | Use |
|---|---:|---|
| `splits/excluded.txt` | 41 | Chinese single-choice items with numerical answers, not scored |
| `splits/shared.txt` | 8,556 | all scored PetroBench-zh, 40 per type from each PetroBench-en topic file, FormationEval and SuperGPQA petroleum in full |
| `splits/step_by_step.txt` | 2,660 | all 1,900 PetroBench-zh calculations and 40 from each PetroBench-en topic file |

Question ids have the form `petrobench/<zh|en>/<file>/<id>`, `formationeval/<id>` or `supergpqa/oil/<uuid>`.

## Repository layout

```text
src/petrodrill_bench/
  loaders.py     read the three test sets into one record format
  prompts.py     answer-only and step-by-step prompts
  judge.py       answer extraction and scoring
  score.py       score a prediction file (CLI)
  run_vllm.py    local inference with vLLM (CLI)
  run_api.py     inference through an OpenAI-compatible API (CLI)
  prepare.py     download and verify the test sets (CLI)
  splits/        question-id lists
  checksums.txt  sha256 of every downloaded file
tests/           unit tests and count checks
examples/        a minimal prediction file
```

## 📊 Evaluation results

Accuracy (%) from the paper, answer-only. PetroDrill values are means over 3 training seeds.

| Model | zh SC | zh MC | zh Calc | en SC | en MC | en Calc | FE | SG | Macro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-4B | 83.5 | 53.5 | 21.2 | 79.3 | 46.5 | 21.3 | 87.3 | 32.1 | 53.1 |
| PetroDrill-4B | 85.4 | 71.0 | 30.8 | 81.5 | 65.0 | 29.1 | 88.3 | 40.2 | 61.4 |
| Qwen3-8B | 82.8 | 53.4 | 11.6 | 78.9 | 46.7 | 10.8 | 83.0 | 33.0 | 50.0 |
| PetroDrill-8B | 85.2 | 70.4 | 30.4 | 81.2 | 65.3 | 29.1 | 86.9 | 40.2 | 61.1 |
| Qwen3.5-9B | 85.7 | 59.6 | 23.7 | 81.3 | 49.4 | 24.5 | 87.9 | 40.2 | 56.5 |
| PetroDrill-9B | **85.9** | **72.6** | **35.3** | **82.9** | **66.4** | **33.7** | **90.4** | **47.0** | **64.3** |
| Qwen3-14B | 85.0 | 56.3 | 25.9 | 80.7 | 48.0 | 24.5 | 86.3 | 34.8 | 55.2 |
| Llama-3.1-8B-Instruct | 73.6 | 51.7 | 10.4 | 73.5 | 49.6 | 9.69 | 81.4 | 25.0 | 46.9 |

zh/en: PetroBench-zh/en; SC, MC, Calc: single-choice, multiple-choice, calculation; FE: FormationEval; SG: SuperGPQA petroleum subset (112 questions, so expect larger variation).

On the 8,556 shared questions, the teacher model DeepSeek-V4.1-Flash (thinking disabled) has a macro average of 65.4 and PetroDrill-9B 64.6.

## 📚 Citation

If you use PetroDrill-Bench, please cite the paper and the three test sets:

```bibtex
@misc{qu2026petrodrill,
  title  = {PetroDrill adapts small language models to petroleum engineering with synthetic textbook exercises},
  author = {Zhongke Qu and Yusong Xu and Xinzhuo Li and Bolang Jia and Hailong Qu and Junwei Su},
  year   = {2026},
  note   = {Preprint}
}

@misc{petrobench2025,
  title  = {PetroBench},
  author = {{my2000cup}},
  year   = {2025},
  howpublished = {\url{https://huggingface.co/datasets/my2000cup/PetroBench}}
}

@misc{ermilov2026formationeval,
  title  = {FormationEval, an open multiple-choice benchmark for petroleum geoscience},
  author = {Almaz Ermilov},
  year   = {2026},
  eprint = {2601.02158},
  archivePrefix = {arXiv}
}

@inproceedings{supergpqa2025,
  title     = {SuperGPQA: Scaling LLM Evaluation across 285 Graduate Disciplines},
  author    = {{M-A-P Team} and Xinrun Du and Yifan Yao and others},
  booktitle = {Advances in Neural Information Processing Systems (Datasets and Benchmarks Track)},
  year      = {2025}
}
```

## 📄 License

The code is released under the [MIT License](LICENSE). The test questions are not included and remain under their own licences; see [Third-party notices](THIRD_PARTY_NOTICES.md).
