"""Compare release policies on the tested disclosure cases -> reports/disclosure.md (synthetic)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from disclosure import CELLS, differencing_findings, publish_series, single_release_findings, suppress_row  # noqa: E402

STATUS_CASES = {  # synthetic per-year status counts
    "one small cell (8/6/2)": {"Completed": 8, "Canceled": 6, "No Show": 2},
    "two small cells (9/3/2)": {"Completed": 9, "Canceled": 3, "No Show": 2},
    "no small cells (40/12/7)": {"Completed": 40, "Canceled": 12, "No Show": 7},
    "true zero (20/6/0)": {"Completed": 20, "Canceled": 6, "No Show": 0},
}
MONTHS_R1 = {"2025-01": 40, "2025-02": 37, "2025-03": 52}
MONTHS_R2 = {"2025-01": 43, "2025-02": 37, "2025-03": 61}  # 3 and 9 late records arrive


def main():
    rows, out = [], {}
    for policy in ("cell", "complement", "frozen"):
        disclosed, retained, total_cells = 0, 0, 0
        detail = []
        for name, row in STATUS_CASES.items():
            pub = suppress_row(row, policy)
            f = single_release_findings(pub)
            disclosed += bool(f)
            retained += sum(pub[c] is not None for c in CELLS)
            total_cells += len(CELLS)
            detail.append({"case": name, "published": pub, "findings": f})
        r1 = publish_series(MONTHS_R1, None, policy)
        r2 = publish_series(MONTHS_R2, r1, policy)
        diff = differencing_findings(r1, r2)
        stale = [k for k in MONTHS_R2 if r2[k] is not None and r2[k] != MONTHS_R2[k]]
        out[policy] = {"status": detail, "release1": r1, "release2": r2, "differencing": diff, "stale_months": stale}
        rows.append(f"| {policy} | {disclosed} of {len(STATUS_CASES)} | {retained} of {total_cells} | "
                    f"{len(diff)} ({'; '.join(diff) or 'none'}) | {len(stale)} |")
    md = ["# Disclosure checks on synthetic releases (K = 5)", "",
          "Status rows publish Completed / Canceled / No Show plus an exact total. Monthly visits are published in",
          "two releases; release 2 adds 3 late records to January and 9 to March.", "",
          "| policy | status rows with a recoverable small cell | status cells published | release-to-release differences < K | months held at the previous value |",
          "|---|---|---|---|---|", *rows, "",
          "Patterns covered and not covered are listed in src/disclosure.py."]
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/disclosure.md").write_text("\n".join(md) + "\n")
    (ROOT / "reports/disclosure.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
