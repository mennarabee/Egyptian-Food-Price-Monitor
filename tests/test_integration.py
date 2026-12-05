import pandas as pd

from src.integration import merge_market_governorates


def test_merge_market_governorates_treats_blank_national_match_as_unmatched():
    merged = pd.DataFrame({"market": ["National Average", "Cairo"]})
    datasets = {
        "governorates": pd.DataFrame({"governorate": ["Cairo"]}),
        "market_review": pd.DataFrame({
            "market_name": ["National Average", "Cairo"],
            "matched_governorate": ["", "Cairo"],
            "status": [
                "National level - no governorate match",
                "Matched",
            ],
        }),
    }

    result, report = merge_market_governorates(merged, datasets)

    national = result.loc[result["market"].eq("National Average")].iloc[0]
    cairo = result.loc[result["market"].eq("Cairo")].iloc[0]
    assert national["geographic_level"] == "national"
    assert pd.isna(national["governorate"])
    assert cairo["governorate"] == "Cairo"
    assert report["national_records"] == 1
