"""New files go into a dedicated run directory. Never replace the project's reports."""

import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = ROOT / "outputs"
STATE = OUT / "risk_suite"
MODELS = ROOT / "models" / "disclosure_v1_verified"
PROJECT_PYTHON = Path(
    os.getenv(
        "RISK_PROJECT_PYTHON",
        ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"),
    )
)
CPU_PYTHON = Path(
    os.getenv(
        "RISK_CPU_PYTHON",
        Path(os.getenv("LOCALAPPDATA", str(Path.home())))
        / "FinancialRiskClassifierVenv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python"),
    )
)
