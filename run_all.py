"""Run the whole project in order. Takes about three minutes on a normal laptop."""

import subprocess
import sys
import time
from pathlib import Path

STEPS = [
    "step1_load_and_match",
    "step2_check_data",
    "step3_warning_signs",
    "step4_set_and_test_score",
    "step5_compare_models",
    "step6_worth_checking",
    "step7_report_tables",
    "step8_run_sql",
    "step9_charts",
    "step10_excel_tool",
]

if __name__ == "__main__":
    source = Path(__file__).parent / "src"
    for name in STEPS:
        start = time.time()
        print(f"\n===== {name} =====", flush=True)
        subprocess.run([sys.executable, str(source / f"{name}.py")], check=True)
        print(f"done in {time.time() - start:.0f} seconds", flush=True)
