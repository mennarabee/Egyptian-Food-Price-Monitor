from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
REJECTED_DIR = ROOT / "data" / "rejected"
REPORTS_DIR = ROOT / "reports"

RAW_FILES = [
    "fao_raw_kg.csv",
    "fao_raw_liter.csv",
    "fao_raw_unit.csv",
]

SERIES_KEYS = ["source_file", "source_column"]

TRACE_COLUMNS = ["source_file", "raw_row_id", "source_column"]

OBSERVATION_KEYS = [
    "iso3_country_code",
    "Date",
    "commodity",
    "market",
    "price_type",
    "currency",
    "unit",
]

UNIT_CONVERSIONS = {
    "kg": ("kg", 1.0),
    "g": ("kg", 1000.0),
    "gram": ("kg", 1000.0),
    "5 kg": ("kg", 0.2),
    "10 kg": ("kg", 0.1),
    "tonne": ("kg", 0.001),
    "liter": ("liter", 1.0),
    "litre": ("liter", 1.0),
    "ml": ("liter", 1000.0),
    "1 unit": ("unit", 1.0),
    "unit": ("unit", 1.0),
}

COMMODITY_UNITS = {
    "Bananas": "kg",
    "Beef meat": "kg",
    "Onions": "kg",
    "Potatoes": "kg",
    "Rice (packaged)": "kg",
    "Rice (unpackaged)": "kg",
    "Sugar": "kg",
    "Tomatoes": "kg",
    "Wheat": "kg",
    "Wheat (flour)": "kg",
    "Milk": "liter",
    "Chicken": "unit",
    "Eggs": "unit",
}
