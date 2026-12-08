# Third-party notices

The original PetroDrill-Bench code is covered by the [MIT license](LICENSE).

## Test data

This repository does **not** contain or redistribute any test questions.
`python -m petrodrill_bench.prepare` downloads them from their original repositories
at the revisions listed below. The questions remain under their own licences and
terms; check them before reuse.

| Test set | Source | Revision | Licence |
|---|---|---|---|
| PetroBench | [my2000cup/PetroBench](https://huggingface.co/datasets/my2000cup/PetroBench) | `7a9512c` | MIT (dataset card) |
| FormationEval v0.1 | [AlmazErmilov/FormationEval](https://huggingface.co/datasets/AlmazErmilov/FormationEval) | `6abfc9f` | See the dataset card and the [project repository](https://github.com/AlmazErmilov/FormationEval-an-Open-Benchmark-for-Oil-Gas-Geoscience-MCQ-Evaluation); per-item source attributions are in the data |
| SuperGPQA | [m-a-p/SuperGPQA](https://huggingface.co/datasets/m-a-p/SuperGPQA) | `4430d44` | ODC-BY |

The split files in `src/petrodrill_bench/splits/` list question identifiers only.

Please cite the original test sets when you report results on them (see the
[README](README.md#citation)).
