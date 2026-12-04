# Egyptian Food Price Monitor
## Visualization Notes

All figures are generated automatically by `src/visualization.py` from `data/interim/monthly_prices.csv` and saved in `reports/figures/`. Prices are retail prices in EGP (national average), shown per kg, per liter or per unit as indicated on each chart.

### 1. Monthly Food Price Trends

![Monthly food price trends](figures/01_monthly_price_trends.png)

**Finding:** Prices were flat or rising slowly until about 2022, then rose sharply from 2023 for most commodities. Beef meat went from about 170 EGP/kg (2022 median) to about 453 EGP/kg in October 2026, and onions spiked to about 36 EGP/kg in January 2024 before falling back to 15-20 EGP/kg. Tomatoes and potatoes are the most volatile from month to month.

### 2. Monthly Year-over-Year Price Changes

![Monthly year-over-year price changes](figures/02_yoy_price_trends.png)

**Finding:** Year-over-year increases peaked in 2023 for most commodities (eggs +99% in February, chicken +114% in March, beef +94% in June), and onions reached +429% in September 2023 from a base of only about 4.5 EGP/kg. Eggs have been below the previous year's price every month since mid-2025 (-20% in October 2026), while tomatoes show repeated sharp spikes, including +353% in March 2026.

### 3. Annual Food Price Trends

![Annual food price trends](figures/03_annual_price_trends.png)

**Finding:** Annual median prices were mostly flat through 2021 and then stepped up: beef rose from about 169 EGP/kg in 2022 to 399 in 2024 and 448 in 2026, milk from 13.7 to 35.7 EGP/liter, and chicken from 55.9 to 110.8 EGP/unit between 2022 and 2023. Sugar rose from 13.9 to 42.8 EGP/kg between 2022 and 2024.

*Note: the kg panel uses a log scale so beef does not flatten the other commodities. 2026 covers January to October only, and commodity-years with fewer than 6 observed months are left out.*

### 4. Year-over-Year Price Change Heatmap

![Year-over-year price change heatmap](figures/04_yoy_heatmap.png)

**Finding:** 2023 is the peak year: every commodity's average YoY change was positive, from +25% (bananas) to +311% (onions), with a median of about +76%. Since 2025 most commodities have averaged within roughly +/-20%, with exceptions in bananas (+74% in 2025), potatoes (-33% in 2025, +48% in 2026) and tomatoes (+140% in 2026, January to October).

*Note: the colour scale is capped at 150%, so Onions 2023 (+311%) saturates the scale; that rise starts from a very low base of about 4-5 EGP/kg. White cells mean no YoY value is available.*

### 5. Seasonal Food Price Patterns

![Seasonal food price patterns](figures/05_seasonal_price_patterns.png)

**Finding:** After removing the long-term trend, most commodities stay within about +/-7% of their 12-month moving average all year, so they show little seasonality. The clearest seasonal swings are in tomatoes (about +40% in October, about -20% in January), potatoes (about +23% in November, about -17% in June), bananas (about +15% in September, about -12% in February) and onions (about 13-15% above average in January to April and 13-15% below in June to September).

*Note: the index is each month's price divided by its centred 12-month moving average, times 100. These patterns are exploratory: each calendar month is averaged over only about 5-12 years, and a few extreme years can influence the result.*

### 6. Latest Available Food Prices

![Latest available food prices](figures/06_latest_commodity_prices.png)

**Finding:** In October 2026 (the latest month for all commodities), beef meat is by far the most expensive kg item at about 453 EGP/kg, followed by bananas (40.7), sugar (40.0) and packaged rice (39.1), while onions are the cheapest at about 20 EGP/kg; milk is 36.4 EGP/liter. Chicken (139.5) and eggs (4.4) share the "unit" panel but are not directly comparable, because a unit appears to mean a whole bird for chicken and a single egg for eggs.

---

## General Notes and Limitations

- The dataset covers January 2015 through October 2026. Coverage starts at different dates: January 2015 (potatoes, unpackaged rice, sugar, tomatoes, wheat flour), October 2015 (beef meat), January 2017 (chicken, milk, packaged rice), October 2020 (bananas, eggs, wheat) and May 2021 (onions).
- Some months are missing. Bananas, eggs and wheat have no data for June to September 2021, onions are missing 9 months between June 2021 and March 2022, and several other commodities miss one or two months. Charts show these gaps as breaks in the line instead of connecting across them.
- Year-over-year change compares each month with the same month of the previous year, matched by date. It is empty when the previous year's month is missing (159 of 1,452 rows).
- Each commodity has one observation per month, so the monthly median equals the reported national-average value.
- The dataset contains retail prices only; wholesale records were not available in the cleaned dataset.
- All available observations represent the National Average market.
- Commodities use different standardized units (kg, liter, unit), so price levels should only be compared within the same unit.
- 2026 is incomplete (January to October). Figures 3 and 4 mark this on the chart.
- Very large YoY percentages (for example onions in 2023) partly reflect very low starting prices, so they should be read together with the price level in Figure 1.
- The visualizations describe observed price movements and do not establish the causes of price changes.

## Conclusion

Food prices in Egypt were relatively stable until about 2022 and rose sharply from 2023, with the largest year-over-year increases in 2023 and, for tomatoes and potatoes, again in 2026. Since 2025 year-over-year changes have been small for most commodities, although beef and milk are still rising (about +9% in October 2026), and prices remain far above their pre-2022 levels. Seasonal swings are small after removing the trend, except for tomatoes, potatoes, bananas and onions.