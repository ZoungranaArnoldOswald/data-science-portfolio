"""One command to rebuild everything: source data -> warehouse -> tests -> charts.

    python run_pipeline.py
"""
import subprocess
import sys

STEPS = [
    ["src/generate_source_data.py"],
    ["src/build_warehouse.py"],
    ["-m", "pytest", "-q"],
    ["src/report.py"],
]

for step in STEPS:
    print(f"\n$ python {' '.join(step)}")
    if subprocess.call([sys.executable, *step]) != 0:
        sys.exit(f"Step failed: {' '.join(step)}")
print("\nDone. Charts are in reports/, the warehouse in warehouse/mfi.duckdb")
