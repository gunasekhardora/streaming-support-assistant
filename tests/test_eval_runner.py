import subprocess
import sys
from pathlib import Path


def test_eval_runner() -> None:
    root = Path(__file__).resolve().parents[1]
    subprocess.check_call([sys.executable, str(root / "scripts" / "run_evals.py")], cwd=root)
