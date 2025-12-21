"""Small script to load and briefly explore an Excel dataset using pandas.

Usage: run from the workspace (or from any location) - the script uses an absolute path to the dataset.
It prints shape, columns, dtypes, missing counts, head, and descriptive stats.
"""
from __future__ import annotations
import sys
from pathlib import Path


DATA_PATH = Path(r"C:\Users\USER\OneDrive\Desktop\Employment\data\data.xlsx")


def main() -> int:
    try:
        import pandas as pd
    except Exception as e:  # pragma: no cover - environment dependent
        print("ERROR: pandas is not installed or failed to import.")
        print("Install pandas (and openpyxl for .xlsx) and re-run. Example: pip install pandas openpyxl")
        print("Exception:", e)
        return 1

    if not DATA_PATH.exists():
        print(f"ERROR: dataset not found at {DATA_PATH}")
        return 2

    try:
        df = pd.read_excel(DATA_PATH)
    except Exception as e:
        print("ERROR: failed to read the Excel file. You may need 'openpyxl' installed for .xlsx files.")
        print("Exception:", e)
        return 3

    print(f"Loaded: {DATA_PATH}")
    print("=" * 80)
    print("Shape:", df.shape)
    print("\nColumns:")
    for i, c in enumerate(df.columns, start=1):
        print(f"  {i}. {c}")

    print("\nDtypes:")
    print(df.dtypes)

    print("\nMissing values (per column):")
    print(df.isnull().sum())

    print("\nSample (first 10 rows):")
    # to_string to avoid truncated display in some terminals
    print(df.head(10).to_string(index=False))

    print("\nNumeric summary (describe):")
    try:
        print(df.describe().to_string())
    except Exception:
        print("  (no numeric columns or describe failed)")

    print("\nFull describe (all dtypes):")
    try:
        print(df.describe(include='all').to_string())
    except Exception:
        print("  (describe(include='all') failed)")

    # Show top value counts for object / categorical columns
    obj_cols = [c for c, t in df.dtypes.items() if t == 'object']
    if obj_cols:
        print("\nTop value counts for object columns (up to 10 each):")
        for c in obj_cols:
            print(f"\nColumn: {c} (unique: {df[c].nunique(dropna=True)})")
            try:
                print(df[c].value_counts(dropna=False).head(10).to_string())
            except Exception as e:
                print(f"  (value_counts failed: {e})")

    # Simple missing / completeness summary
    total_cells = df.size
    missing_total = df.isnull().sum().sum()
    print("\nMissing summary:")
    print(f"  Total cells: {total_cells}")
    print(f"  Missing cells: {missing_total}")
    if total_cells:
        print(f"  Percent missing: {missing_total / total_cells * 100:.2f}%")

    print("\nDone.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
