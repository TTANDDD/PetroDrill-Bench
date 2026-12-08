[English](README.md) | [简体中文](README_CN.md)

<h1 align="center">PetroDrill-Bench</h1>
<p align="center"><strong>PetroDrill 论文使用的石油工程评测套件</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a></p>

PetroDrill-Bench 在三个公开测试集共 **44,857 道石油工程题**上为语言模型评分，提示词、子集划分和判分规则与论文 *PetroDrill adapts small language models to petroleum engineering with synthetic textbook exercises* 完全一致。用本仓库重新给论文保存的模型输出评分，可以复现论文表 4 的全部石油栏目分数、与教师的同题对比分数和分步作答的计算题分数。

| 测试集 | 语言 | 计分题型 | 计分题数 |
|---|---|---|---:|
| [PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench)-zh | 中文 | 单选 1,859，多选 1,900，计算 1,900 | 5,659 |
| [PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench)-en | 英文 | 单选 14,740，多选 14,907，计算 8,934 | 38,581 |
| [FormationEval](https://huggingface.co/datasets/AlmazErmilov/FormationEval) v0.1 | 英文 | 单选 505 | 505 |
| [SuperGPQA](https://huggingface.co/datasets/m-a-p/SuperGPQA) 石油子集 | 英文 | 单选 112 | 112 |
| **合计** | | | **44,857** |

本仓库只含代码、题号列表和校验值，**不再分发任何测试题**；题目从原仓库按固定版本下载。中文 PetroBench 标为单选的 1,900 题中有 41 道的标准答案是数字，不计分（见 `splits/excluded.txt`）。

## 💾 安装

需要 Python 3.9 及以上，判分不依赖第三方包。

```bash
git clone https://github.com/TTANDDD/PetroDrill-Bench.git
cd PetroDrill-Bench
python -m pip install -e .            # 只判分
python -m pip install -e ".[vllm]"    # 加上 vLLM 本地推理
python -m pip install -e ".[api]"     # 加上 OpenAI 兼容接口推理
```

## 💾 下载测试集

```bash
python -m petrodrill_bench.prepare --data-root data
```

脚本按论文使用的版本从 Hugging Face 下载 114 个 PetroBench 专题文件、FormationEval v0.1 和 SuperGPQA，抽出领域为 *Petroleum and Natural Gas Engineering* 的 112 道 SuperGPQA 题，再按 `checksums.txt` 校验全部 116 个文件（落盘约 67 MB）。国内可设 `HF_ENDPOINT=https://hf-mirror.com` 走镜像；`--check` 只校验已有文件。

## 🚀 评测模型

### 1. 生成模型输出

用 vLLM，按论文设置（bfloat16、贪心解码、关闭思考、最多 32 个新 token）：

```bash
python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b --data-root data
```

2,660 道计算题的分步作答（最多 4,096 个新 token）：

```bash
python -m petrodrill_bench.run_vllm --model Qwen/Qwen3.5-9B --out results/qwen3.5-9b --mode step --data-root data
```

用 OpenAI 兼容接口（温度 0），例如在论文与教师对比用的 8,556 道同题子集上：

```bash
export OPENAI_BASE_URL="https://your-api-endpoint/v1"
export OPENAI_API_KEY="your-api-key"
python -m petrodrill_bench.run_api --model your-model --out results/your-model --subset shared --data-root data
```

也可以用其他推理框架：用 `petrodrill_bench.prompts.build_prompt(record)` 生成用户消息，每题写一行 `{"uid": ..., "pred": "<模型原始输出>"}`。

### 2. 评分

```bash
python -m petrodrill_bench.score --preds results/qwen3.5-9b/preds.jsonl \
    --step results/qwen3.5-9b/preds_step.jsonl --data-root data
```

`--subset shared` 只评 8,556 道同题，`--json scores.json` 保存结果。某个栏目只有全部题都有输出时才给分，否则显示缺多少题。

## 判分规则

- **单选**：抽出的字母与标准答案相同。
- **多选**：抽出的字母集合与标准答案完全一致。
- **计算**：|预测 − 标准答案| / |标准答案| ≤ 1%。
- **宏平均**：8 个栏目（PetroBench 中、英文 × 单选、多选、计算，FormationEval，SuperGPQA 石油子集）等权平均。
- 默认**只答结果**：模型只输出选项字母或最终数值。**分步作答**允许模型先写简要推导，最后一行写 `答案：<结果>`，判分读取这一行的数值（能识别科学计数法）。

所有题的提示词指令都是中文，与论文一致；要得到可比的分数，请不要改动。

## 子集

| 文件 | 题数 | 用途 |
|---|---:|---|
| `splits/excluded.txt` | 41 | 答案是数字的中文单选题，不计分 |
| `splits/shared.txt` | 8,556 | 计分的全部 PetroBench-zh、PetroBench-en 每个专题文件每种题型 40 题、FormationEval 与 SuperGPQA 石油子集全部 |
| `splits/step_by_step.txt` | 2,660 | PetroBench-zh 全部 1,900 道计算题和 PetroBench-en 每个专题文件 40 道计算题 |

## 📊 评测结果

见 [英文 README](README.md#evaluation-results) 中的表格（论文表 4 的石油栏目）。

## 📚 引用

请同时引用本论文和三个测试集，BibTeX 见 [英文 README](README.md#citation)。

## 📄 许可

代码采用 [MIT 许可](LICENSE)。测试题不在本仓库中，沿用各自的许可，见 [第三方声明](THIRD_PARTY_NOTICES.md)。
