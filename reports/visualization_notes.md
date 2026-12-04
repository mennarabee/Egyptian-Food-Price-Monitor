# Egyptian Food Price Monitor
## Visualization Notes

### 1. Monthly Food Price Trends

**Figure:** `01_monthly_price_trends.png`

This visualization illustrates monthly changes in food prices across the 13 commodities included in the dataset.

**Key observations:**
- Most commodities experienced noticeable price increases during 2023 and 2024.
- Beef meat showed a substantial increase, particularly from 2023 onward.
- Chicken prices increased significantly around 2023–2024.
- Onion prices experienced a sharp peak in 2024, followed by a considerable decline.
- Tomatoes and potatoes displayed relatively high price fluctuations throughout the observation period.

**Interpretation:**

The visualization highlights significant changes in food prices over time. However, price levels should be compared only between commodities with equivalent measurement units.

### 2. Monthly Year-over-Year Price Changes

**Figure:** `02_yoy_price_trends.png`

This visualization presents monthly Year-over-Year (YoY) percentage changes for each commodity.

**Key observations:**
- Onions experienced exceptionally high positive YoY changes during 2023.
- Chicken and beef meat also showed substantial increases around 2023–2024.
- Egg prices experienced a period of strong increases followed by negative YoY changes in later observations.
- Tomatoes displayed considerable fluctuations, including several sharp increases.
- Some commodities experienced negative YoY changes, indicating lower prices compared with the corresponding month in the previous year.

**Interpretation:**

The YoY analysis helps identify periods of significant price increases and decreases. It provides a clearer understanding of annual price movements than examining absolute prices alone.

### 3. Annual Food Price Trends

**Figure:** `03_annual_price_trends.png`

This visualization compares annual median food prices, with separate charts for kilograms, liters, and individual units.

**Key observations:**
- Beef meat recorded the highest annual median price among kilogram-based commodities.
- Beef meat experienced a substantial increase between 2022 and 2024.
- Milk prices increased considerably from 2023 onward.
- Chicken prices showed a sharp increase around 2023–2024.
- Several other commodities also experienced increases during this period.

**Interpretation:**

Annual aggregation provides a broader view of long-term price movements and reduces the effect of individual monthly fluctuations.

### 4. Year-over-Year Price Change Heatmap

**Figure:** `04_yoy_heatmap.png`

This heatmap displays average YoY percentage changes for each commodity across different years.

**Key observations:**
- 2023 stands out as a period of substantial price increases across several commodities.
- Onions recorded an exceptionally high average YoY increase in 2023.
- Beef meat, chicken, and milk also experienced considerable increases during this period.
- Some commodities displayed negative average YoY changes in certain years.
- Price movements varied considerably between commodities.

**Interpretation:**

The heatmap makes it easier to identify periods of unusual price movements and compare annual price changes across different food commodities.

### 5. Seasonal Food Price Patterns

**Figure:** `05_seasonal_price_patterns.png`

This visualization examines average monthly price patterns using a normalized price index.

Each commodity is normalized against its own average price, with 100 representing its average level.

**Key observations:**
- Different commodities exhibit different monthly price patterns.
- Some commodities show noticeable peaks during particular calendar months.
- Tomatoes, potatoes, and bananas display relatively noticeable fluctuations.
- Other commodities show comparatively stable monthly patterns.

**Interpretation:**

The seasonal index provides a descriptive comparison of monthly price patterns while accounting for differences in the average price levels of commodities.

These patterns should be treated as exploratory observations rather than definitive evidence of recurring seasonal effects.

### 6. Latest Available Food Prices

**Figure:** `06_latest_commodity_prices.png`

This visualization compares the latest available median price for each commodity, with separate charts for kilograms, liters, and individual units.

**Key observations:**
- Beef meat has the highest latest recorded price among kilogram-based commodities.
- Bananas, sugar, and packaged rice also have relatively high recorded prices within the kilogram group.
- Milk has a latest recorded price of approximately 36 EGP per liter.
- Chicken has a substantially higher recorded price than eggs within the individual-unit group.

**Interpretation:**

This visualization provides a snapshot of the latest available food prices. Comparisons should be made within the same measurement unit, and observation dates may differ between commodities.

---

## General Notes and Limitations

- The dataset covers January 2015 through October 2026.
- The latest available year, 2026, contains incomplete annual observations.
- The dataset contains retail prices only; wholesale records were not available in the cleaned dataset.
- All available observations represent the National Average market.
- Commodities use different standardized measurement units, including kilograms, liters, and individual units.
- Missing YoY values occur when corresponding observations from the previous year are unavailable.
- Some commodities have shorter historical coverage than others.
- The visualizations describe observed price movements and do not establish the causes of price changes.

## Conclusion

The six visualizations provide different perspectives on food price movements in Egypt, including monthly trends, annual changes, YoY variations, descriptive seasonal patterns, and the latest available prices.

Together, they help identify major price movements, compare commodity trends, and explore changes in food prices over the available observation period.