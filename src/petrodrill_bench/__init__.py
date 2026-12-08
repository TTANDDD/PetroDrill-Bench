"""PetroDrill-Bench: the petroleum evaluation suite used in the PetroDrill paper."""

__version__ = "1.0.0"

COLUMNS = [
    ("PetroBench-zh", "single"),
    ("PetroBench-zh", "multi"),
    ("PetroBench-zh", "calc"),
    ("PetroBench-en", "single"),
    ("PetroBench-en", "multi"),
    ("PetroBench-en", "calc"),
    ("FormationEval", "single"),
    ("SuperGPQA-petroleum", "single"),
]
"""The 8 evaluation columns. The macro average weights them equally."""

COLUMN_NAMES = ["zh SC", "zh MC", "zh Calc", "en SC", "en MC", "en Calc", "FE", "SG"]
