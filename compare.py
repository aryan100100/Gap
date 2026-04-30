"""
Side-by-side comparison of v1 (prototype) vs v2 (multi-agent) gap analyzer.
Each version runs in its own subprocess via runner.py to prevent module conflicts.

Usage:
    AWS_PROFILE=tca-dev python compare.py
    AWS_PROFILE=tca-dev python compare.py --csv path/to/file.csv
"""

import argparse
import json
import os
import subprocess
import sys
import time
import warnings

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(ROOT, "runner.py")

TEST_CSVS = {
    "Synonym CSV": os.path.join(
        ROOT,
        "..",
        "file_with_synonyms_columns_missing_data - final_testing_csv_with_synonym_headers.csv",
    ),
    "Invoice CSV": os.path.join(ROOT, "..", "Invoice.csv"),
    "Trap Names CSV": os.path.join(ROOT, "..", "trap_names.csv"),
    "ERP Abbreviations CSV": os.path.join(ROOT, "..", "erp_abbreviations.csv"),
    "Almost Right CSV": os.path.join(ROOT, "..", "almost_right.csv"),
}


def run_version(version: str, csv_path: str) -> dict:
    """Run a version in a subprocess and return parsed results including latency."""
    try:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, RUNNER, version, csv_path],
            capture_output=True,
            text=True,
            env=os.environ.copy(),
            cwd=ROOT,
        )
        elapsed = time.perf_counter() - t0

        if proc.returncode != 0 or not proc.stdout.strip():
            err = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "no output"
            return {"error": err, "summary": {}, "readiness_score": 0, "latency": elapsed}

        data = json.loads(proc.stdout.strip())
        summary = data.get("summary", {})
        mapped = {k: v for k, v in summary.items() if v is not None}
        return {
            "score": data.get("readiness_score", 0),
            "mapped": mapped,
            "summary": summary,
            "error": data.get("error"),
            "latency": elapsed,
        }
    except Exception as e:
        return {"error": str(e), "score": 0, "mapped": {}, "summary": {}, "latency": 0.0}


def print_comparison(csv_label: str, r1: dict, r2: dict):
    all_fields = sorted(
        set(list(r1.get("summary", {}).keys()) + list(r2.get("summary", {}).keys()))
    )

    print(f"\n{'=' * 80}")
    print(f"  {csv_label}")
    print(f"{'=' * 80}")

    if r1.get("error"):
        print(f"  v1 ERROR: {r1['error']}")
    if r2.get("error"):
        print(f"  v2 ERROR: {r2['error']}")

    l1 = r1.get("latency", 0.0)
    l2 = r2.get("latency", 0.0)
    faster = "v1" if l1 < l2 else "v2"
    speedup = max(l1, l2) / min(l1, l2) if min(l1, l2) > 0 else float("inf")

    print(f"\n  {'':35}  {'v1 (prototype)':>16}  {'v2 (multi-agent)':>16}")
    print(f"  {'Readiness Score':35}  {r1['score']:>15.2f}%  {r2['score']:>15.2f}%")
    print(f"  {'Fields Mapped':35}  {len(r1['mapped']):>16}  {len(r2['mapped']):>16}")
    print(f"  {'Latency':35}  {l1:>14.2f}s  {l2:>14.2f}s")
    print(f"  {'Speed':35}  {faster} is {speedup:.1f}x faster")

    print(f"\n  {'Field':<38} {'v1':^14} {'v2':^14} {'Note'}")
    print(f"  {'-' * 38} {'-' * 14} {'-' * 14} {'-' * 24}")

    for field in all_fields:
        v1_val = r1.get("summary", {}).get(field)
        v2_val = r2.get("summary", {}).get(field)
        v1_col = v1_val.get("from", [None])[0] if isinstance(v1_val, dict) else None
        v2_col = v2_val.get("from", [None])[0] if isinstance(v2_val, dict) else None

        v1_str = f"✓ {v1_col[:12]}" if v1_col else "✗ null"
        v2_str = f"✓ {v2_col[:12]}" if v2_col else "✗ null"

        if v1_col and not v2_col:
            note = "⚠  v1 false positive?"
        elif not v1_col and v2_col:
            note = "✚  v2 recovered"
        elif v1_col and v2_col and v1_col != v2_col:
            note = "≠  different cols"
        else:
            note = ""

        print(f"  {field:<38} {v1_str:<14} {v2_str:<14} {note}")

    fp_candidates = [
        f for f in all_fields if r1.get("summary", {}).get(f) and not r2.get("summary", {}).get(f)
    ]
    if fp_candidates:
        print("\n  ⚠  False positives in v1 (mapped by v1, rejected by v2 critic):")
        for f in fp_candidates:
            col = (
                r1["summary"][f].get("from", [None])[0]
                if isinstance(r1["summary"].get(f), dict)
                else "?"
            )
            print(f"     • {f:<40} → '{col}'")

    recovered = [
        f for f in all_fields if not r1.get("summary", {}).get(f) and r2.get("summary", {}).get(f)
    ]
    if recovered:
        print("\n  ✚  Fields recovered by v2 (missed by v1, found by v2):")
        for f in recovered:
            col = (
                r2["summary"][f].get("from", [None])[0]
                if isinstance(r2["summary"].get(f), dict)
                else "?"
            )
            print(f"     • {f:<40} → '{col}'")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="Path to a specific CSV file to test")
    args = parser.parse_args()

    csvs = {"Custom CSV": args.csv} if args.csv else TEST_CSVS

    timing_rows = []

    for label, csv_path in csvs.items():
        csv_path = os.path.abspath(csv_path)
        if not os.path.exists(csv_path):
            print(f"\nSkipping '{label}' — file not found: {csv_path}")
            continue

        print(f"\nRunning v1 on {label}...")
        r1 = run_version("v1", csv_path)

        print(f"Running v2 on {label}...")
        r2 = run_version("v2", csv_path)

        print_comparison(label, r1, r2)
        timing_rows.append((label, r1.get("latency", 0.0), r2.get("latency", 0.0)))

    if len(timing_rows) > 1:
        print(f"\n{'=' * 80}")
        print("  LATENCY SUMMARY")
        print(f"{'=' * 80}")
        print(f"  {'CSV':<30}  {'v1 (s)':>10}  {'v2 (s)':>10}  {'faster':>10}  {'speedup':>8}")
        print(f"  {'-' * 30}  {'-' * 10}  {'-' * 10}  {'-' * 10}  {'-' * 8}")
        total_v1 = total_v2 = 0.0
        for label, l1, l2 in timing_rows:
            faster = "v1" if l1 < l2 else "v2"
            speedup = max(l1, l2) / min(l1, l2) if min(l1, l2) > 0 else float("inf")
            print(f"  {label:<30}  {l1:>10.2f}  {l2:>10.2f}  {faster:>10}  {speedup:>7.1f}x")
            total_v1 += l1
            total_v2 += l2
        print(f"  {'-' * 30}  {'-' * 10}  {'-' * 10}  {'-' * 10}  {'-' * 8}")
        avg_v1 = total_v1 / len(timing_rows)
        avg_v2 = total_v2 / len(timing_rows)
        overall_faster = "v1" if avg_v1 < avg_v2 else "v2"
        overall_speedup = max(avg_v1, avg_v2) / min(avg_v1, avg_v2) if min(avg_v1, avg_v2) > 0 else float("inf")
        print(f"  {'AVERAGE':<30}  {avg_v1:>10.2f}  {avg_v2:>10.2f}  {overall_faster:>10}  {overall_speedup:>7.1f}x")
        print(f"  {'TOTAL':<30}  {total_v1:>10.2f}  {total_v2:>10.2f}")

    print(f"\n{'=' * 80}\n")


if __name__ == "__main__":
    main()
