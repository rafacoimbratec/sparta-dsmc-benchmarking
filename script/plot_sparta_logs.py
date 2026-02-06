# plot_sparta_logs.py
# Parse SPARTA log files (e.g., log.sphere) and generate CSV + plots.
#
# Usage:
#   python plot_sparta_logs.py log.sphere
#   python plot_sparta_logs.py log.11Sep23.mpi_1.sphere log.11Sep23.mpi_4.sphere
#
# Outputs:
#   <logname>.csv
#   Np_vs_step.png
#   CPU_vs_step.png

import re
import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


HEADER_RE = re.compile(r"^\s*Step\s+CPU\b")
ROW_RE = re.compile(
    r"^\s*(\d+)\s+"           # Step
    r"([0-9Ee+\-\.]+)\s+"     # CPU (seconds)
    r"(\d+)\s+"               # Np
    r"(\d+)\s+"               # Natt
    r"(\d+)\s+"               # Ncoll
    r"(\d+)\s+"               # Nscoll
    r"(\d+)\s*$"              # Nscheck
)


def parse_step_table(log_path: Path) -> pd.DataFrame:
    text = log_path.read_text(errors="ignore")
    lines = text.splitlines()

    # SPARTA may print multiple "Step CPU ..." blocks; use the last one.
    header_idx = None
    for i, line in enumerate(lines):
        if HEADER_RE.match(line):
            header_idx = i

    if header_idx is None:
        raise ValueError(f"No 'Step CPU ...' table found in {log_path}")

    rows = []
    for line in lines[header_idx + 1:]:
        m = ROW_RE.match(line)
        if not m:
            # Stop once we already started collecting and table ends
            if rows:
                break
            continue

        rows.append(
            {
                "step": int(m.group(1)),
                "cpu_s": float(m.group(2)),
                "Np": int(m.group(3)),
                "Natt": int(m.group(4)),
                "Ncoll": int(m.group(5)),
                "Nscoll": int(m.group(6)),
                "Nscheck": int(m.group(7)),
            }
        )

    if not rows:
        raise ValueError(f"Found header but no rows parsed in {log_path}")

    return pd.DataFrame(rows)


def save_csv(df: pd.DataFrame, log_path: Path) -> Path:
    out_csv = log_path.with_suffix(log_path.suffix + ".csv")  # e.g. log.sphere.csv
    df.to_csv(out_csv, index=False)
    return out_csv


def plot_np_vs_step(dfs, labels):
    plt.figure()
    for df, label in zip(dfs, labels):
        plt.plot(df["step"], df["Np"], label=label)
    plt.xlabel("Step")
    plt.ylabel("Np (particles)")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("Np_vs_step.png", dpi=200)


def plot_cpu_vs_step(dfs, labels):
    plt.figure()
    for df, label in zip(dfs, labels):
        plt.plot(df["step"], df["cpu_s"], label=label)
    plt.xlabel("Step")
    plt.ylabel("CPU time (s)")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("CPU_vs_step.png", dpi=200)


def main():
    if len(sys.argv) < 2:
        print("Usage: python plot_sparta_logs.py log1 [log2 ...]")
        sys.exit(1)

    log_paths = [Path(p) for p in sys.argv[1:]]

    dfs = []
    labels = []

    for p in log_paths:
        if not p.exists():
            raise FileNotFoundError(f"File not found: {p}")

        df = parse_step_table(p)
        out_csv = save_csv(df, p)
        print(f"[OK] Parsed {p.name}: {len(df)} rows -> {out_csv.name}")

        dfs.append(df)
        labels.append(p.stem)

    plot_np_vs_step(dfs, labels)
    plot_cpu_vs_step(dfs, labels)

    print("[OK] Wrote plots: Np_vs_step.png, CPU_vs_step.png")


if __name__ == "__main__":
    main()
