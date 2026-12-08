"""
Step 2: Initial inspection of the raw Excel dataset.
This script checks sheet names, columns, data types, missing values,
duplicates, numeric/date ranges, and detects any cells containing Persian text.
It saves a clean Markdown report to outputs/tables/data_inspection_summary.md.
"""

import re
from pathlib import Path
import pandas as pd


# Define project paths relative to this script's location
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Data(5).xlsx"
OUTPUT_REPORT_PATH = PROJECT_ROOT / "outputs" / "tables" / "data_inspection_summary.md"

# Expected column names based on the project specification PDF
EXPECTED_COLUMNS = [
    "flight_date",
    "dep_time",
    "arr_time",
    "flight_Num",
    "id",
    "crawled_at",
    "Agancy",
    "origin",
    "dest",
    "price",
    "cabin",
    "aircraft",
    "Airline_Code",
]

# Regex pattern to detect Persian/Arabic characters and Persian/Arabic digits
PERSIAN_REGEX = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")


def contains_persian(value) -> bool:
    """Return True if the cell value contains any Persian/Arabic characters."""
    if pd.isna(value):
        return False
    return bool(PERSIAN_REGEX.search(str(value)))


def inspect_excel_dataset() -> None:
    """Inspect the raw Excel file and export a Markdown summary report."""
    if not RAW_DATA_PATH.exists():
        raise FileNotFoundError(f"Raw data file not found at: {RAW_DATA_PATH}")

    OUTPUT_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Check all sheet names in the Excel workbook
    excel_file = pd.ExcelFile(RAW_DATA_PATH, engine="openpyxl")
    sheet_names = excel_file.sheet_names

    # Load the first sheet for detailed inspection
    first_sheet = sheet_names[0]
    df = pd.read_excel(RAW_DATA_PATH, sheet_name=first_sheet, engine="openpyxl")

    lines = []
    lines.append("# Initial Dataset Inspection Report")
    lines.append("")
    lines.append(f"- **File Path:** `{RAW_DATA_PATH.relative_to(PROJECT_ROOT)}`")
    lines.append(f"- **Sheet Names Found:** `{sheet_names}`")
    lines.append(f"- **Inspected Sheet:** `{first_sheet}`")
    lines.append(f"- **Total Rows:** `{len(df):,}`")
    lines.append(f"- **Total Columns:** `{len(df.columns)}`")
    lines.append(f"- **Exact Duplicate Rows:** `{df.duplicated().sum():,}`")
    lines.append("")

    # Compare actual columns vs. expected columns from the PDF
    actual_cols = list(df.columns)
    missing_expected = [col for col in EXPECTED_COLUMNS if col not in actual_cols]
    unexpected_cols = [col for col in actual_cols if col not in EXPECTED_COLUMNS]

    lines.append("## 1. Column Comparison")
    lines.append(f"- **Actual Columns:** `{actual_cols}`")
    lines.append(f"- **Missing Expected Columns:** `{missing_expected}`")
    lines.append(f"- **Extra / Differently Named Columns:** `{unexpected_cols}`")
    lines.append("")

    # Data types, missing values, and unique counts per column
    lines.append("## 2. Schema, Missing Values & Uniqueness")
    lines.append("| Column | Data Type | Non-Null Count | Missing Count | Missing % | Unique Values |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: |")
    for col in df.columns:
        dtype_str = str(df[col].dtype)
        non_null = int(df[col].notna().sum())
        missing = int(df[col].isna().sum())
        missing_pct = (missing / len(df) * 100) if len(df) > 0 else 0.0
        n_unique = int(df[col].nunique(dropna=True))
        lines.append(
            f"| `{col}` | `{dtype_str}` | {non_null:,} | {missing:,} | {missing_pct:.2f}% | {n_unique:,} |"
        )
    lines.append("")

    # Sample rows
    lines.append("## 3. First 5 Sample Rows")
    lines.append("```text")
    lines.append(df.head(5).to_string())
    lines.append("```")
    lines.append("")

    # Numeric column summary
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    lines.append("## 4. Numeric Columns Summary")
    if numeric_cols:
        lines.append("```text")
        lines.append(df[numeric_cols].describe().to_string())
        lines.append("```")
        for col in numeric_cols:
            non_pos = int((df[col] <= 0).sum())
            lines.append(f"- `{col}` values <= 0: `{non_pos:,}`")
    else:
        lines.append("No numeric columns detected automatically.")
    lines.append("")

    # Datetime and object column ranges / top values
    lines.append("## 5. Column Value Overviews (Top Values & Ranges)")
    for col in df.columns:
        lines.append(f"### `{col}`")
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            lines.append(f"- Min: `{df[col].min()}` | Max: `{df[col].max()}`")
        else:
            top_vals = df[col].value_counts(dropna=False).head(15)
            lines.append("```text")
            lines.append(top_vals.to_string())
            lines.append("```")
        lines.append("")

    # Detect all Persian/Arabic text values across all columns
    lines.append("## 6. Persian Text Detection (For English Translation Mapping)")
    persian_found_any = False
    for col in df.columns:
        mask = df[col].apply(contains_persian)
        count_persian_rows = int(mask.sum())
        if count_persian_rows > 0:
            persian_found_any = True
            unique_persian = df.loc[mask, col].astype(str).value_counts()
            lines.append(f"### Column `{col}` ({count_persian_rows:,} rows contain Persian/Arabic text)")
            lines.append(f"- Unique Persian/Arabic values count: `{len(unique_persian):,}`")
            lines.append("```text")
            lines.append(unique_persian.head(100).to_string())
            lines.append("```")
            if len(unique_persian) > 100:
                lines.append(f"*(Showing top 100 out of {len(unique_persian):,} unique values.)*")
            lines.append("")

    if not persian_found_any:
        lines.append("No Persian/Arabic characters detected in any column.")
        lines.append("")

    # Write report using UTF-8 encoding to preserve all Persian characters cleanly
    report_content = "\n".join(lines)
    OUTPUT_REPORT_PATH.write_text(report_content, encoding="utf-8")

    print("Inspection completed successfully!")
    print(f"Report saved to: {OUTPUT_REPORT_PATH}")
    print(f"Rows: {len(df):,} | Columns: {len(df.columns)} | Sheets: {sheet_names}")


if __name__ == "__main__":
    inspect_excel_dataset()