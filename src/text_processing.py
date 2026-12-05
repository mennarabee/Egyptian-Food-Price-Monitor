
# ==========================================
# Egyptian Food Price Monitor
# Member 3 - Text Processing
# ==========================================

import re
import pandas as pd
from pathlib import Path


# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"

RAW_FILES = [
    "fao_raw_kg.csv",
    "fao_raw_liter.csv",
    "fao_raw_unit.csv"
]

GOV_FILE = INTERIM / "governorates.csv"


# 1. Parse FAO Series Descriptions

def parse_series(description):

    parts = [x.strip() for x in description.split(",", 4)]

    if len(parts) != 5:
        raise ValueError(f"Invalid series: {description}")

    currency, unit = parts[4].rsplit("/", 1)

    return {
        "country": parts[0],
        "price_type": parts[1],
        "market": parts[2],
        "commodity": parts[3],
        "currency": currency,
        "unit": unit,
        "source_column": description
    }


# 2. Normalize Place Names

def normalize_name(name):

    name = str(name).lower().strip()

    name = re.sub(r"\bgovernorate\b", "", name)
    name = re.sub(r"^(al|el)[\s-]*", "", name)
    name = re.sub(r"[^a-z0-9\s]", " ", name)
    name = re.sub(r"\s+", " ", name)

    return name.strip()


# 3. Main Processing

def main():
    INTERIM.mkdir(parents=True, exist_ok=True)

    series = []

    # Read series descriptions from raw FAO files
    for file in RAW_FILES:

        df = pd.read_csv(RAW / file, nrows=0)

        for column in df.columns:

            if column not in ["Date", "iso3_country_code"]:
                record = parse_series(column)
                record["source_file"] = file
                series.append(record)

    series_df = pd.DataFrame(series)

    # Save parsed series
    series_df.to_csv(
        INTERIM / "series_breakdown.csv",
        index=False
    )

    # Read governorates
    governorates = pd.read_csv(GOV_FILE)["governorate"].tolist()

    normalized_governorates = {
        normalize_name(name): name
        for name in governorates
    }

    # Match markets with governorates
    review_path = INTERIM / "market_governorate_match_review.csv"

    # Keep previous manual decisions
    existing_decisions = {}

    if review_path.exists():
        old_review = pd.read_csv(review_path)

        if "manual_decision" in old_review.columns:
            existing_decisions = dict(
                zip(
                    old_review["market_name"],
                    old_review["manual_decision"].astype("string").fillna("")
                )
            )

    review = []

    for market in series_df["market"].unique():

        normalized_market = normalize_name(market)

        if normalized_market == "national average":

            matched = ""
            status = "National level - no governorate match"

        elif normalized_market in normalized_governorates:

            matched = normalized_governorates[normalized_market]
            status = "Matched"

        else:

            matched = ""
            status = "Needs manual review"

        review.append({
            "market_name": market,
            "normalized_name": normalized_market,
            "matched_governorate": matched,
            "status": status,
            "manual_decision": existing_decisions.get(market, "")
        })

    review_df = pd.DataFrame(review)

    review_df.to_csv(review_path, index=False)

    print("Text processing completed successfully.")
    print("Total series:", len(series_df))
    print("Series breakdown saved.")
    print("Market matching review saved.")
    return series_df, review_df


if __name__ == "__main__":
    main()
