from pathlib import Path
import re
import pandas as pd


def parse_monthly_bulletin(file_path: Path) -> pd.DataFrame:
    raw = pd.read_excel(file_path, sheet_name="MonthlyBulletin", engine="odf", header=None)

    report_date = None
    for val in raw.iloc[:5, 0].dropna():
        match = re.search(r"(\d{2}/\d{2}/\d{4})", str(val))
        if match:
            report_date = pd.to_datetime(match.group(1), format="%d/%m/%Y")
            break

    records = []
    current_group = "Unknown"

    for _, row in raw.iterrows():
        col0 = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
        lower_col0 = col0.lower()

        if not col0 or col0.startswith("Monthly Bulletin") or col0.startswith("Report Date"):
            continue
        if "total" in lower_col0 or "overall estate" in lower_col0 or col0.startswith("*") or "note" in lower_col0:
            continue

        # Handle table header rows ('Prison Name', 'Young Offender Institute Name', etc.)
        if col0.endswith("Name"):
            if "young offender" in lower_col0:
                current_group = "Young Offender Institute"
            continue

        op_cap = pd.to_numeric(row.iloc[3], errors="coerce")
        pop = pd.to_numeric(row.iloc[4], errors="coerce")

        # Section headers (e.g. 'Adult Male', 'Female') have no numeric values
        if pd.isna(op_cap) and pd.isna(pop):
            current_group = col0
            continue

        # Skip any summary rows lacking establishment-level operational capacity
        if pd.isna(op_cap):
            continue

        baseline_cna = pd.to_numeric(row.iloc[1], errors="coerce")
        in_use_cna = pd.to_numeric(row.iloc[2], errors="coerce")

        records.append({
            "report_date": report_date,
            "estate_group": current_group,
            "prison_name": col0,
            "baseline_cna": baseline_cna,
            "in_use_cna": in_use_cna,
            "operational_capacity": op_cap,
            "population": pop,
        })

    df = pd.DataFrame(records)
    df["occupancy_pct"] = (df["population"] / df["operational_capacity"] * 100).round(2)
    df["cna_crowding_pct"] = (df["population"] / df["in_use_cna"] * 100).round(2)
    df["headroom"] = df["operational_capacity"] - df["population"]
    return df


def load_all_raw(raw_dir: str = "data/raw") -> pd.DataFrame:
    ods_files = sorted(Path(raw_dir).glob("*.ods"))
    if not ods_files:
        raise FileNotFoundError(f"No .ods files found in {raw_dir}")
    frames = [parse_monthly_bulletin(f) for f in ods_files]
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    df = load_all_raw()
    print(f"Loaded {len(df)} establishment records.")
    print("Estate groups:", df["estate_group"].unique().tolist())
    print("Total Population:", int(df["population"].sum()))
    print("Total Operational Capacity:", int(df["operational_capacity"].sum()))
