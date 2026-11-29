# Egyptian Food Price Monitor

## Project Overview

**Egyptian Food Price Monitor** is a data discovery and analysis project that monitors food prices in Egypt and explores their relationship with key economic indicators.

The project collects data from multiple sources, processes and integrates the datasets, and provides insights into food price trends over time.

## Project Objectives

- Collect and analyze food price data from the FAO.
- Extract inflation and exchange rate data from the World Bank API.
- Scrape governorate and population information.
- Clean and standardize the collected datasets.
- Transform the data to identify food price trends and patterns.
- Visualize the results through meaningful charts and reports.
- Integrate datasets and validate the final output.

## Team Structure

The project is developed by a team of six members, with each member responsible for a specific stage of the data pipeline:

1. **FAO Data Collection & Profiling** – Collecting FAO food price data and performing initial data profiling.
2. **World Bank API & Data Extraction** – Extracting inflation and exchange rate indicators.
3. **Wikipedia Scraping & Text Processing** – Collecting governorate information and processing text data.
4. **Data Cleaning & Standardization** – Handling missing values, duplicates, inconsistencies, and standardizing datasets.
5. **Transformation & Visualization** – Transforming the data and creating visualizations.
6. **Integration, Validation & Publishing** – Integrating datasets, validating results, and preparing the final deliverables.

## Project Structure

```text
Egyptian-Food-Price-Monitor/
│
├── data/
│   ├── raw/              # Original collected datasets
│   ├── interim/          # Intermediate processing outputs
│   ├── rejected/         # Rejected or invalid records
│   └── final/            # Final processed datasets
│
├── src/
│   ├── extraction/       # Data extraction modules
│   ├── scraping/         # Web scraping modules
│   ├── cleaning/         # Data cleaning modules
│   ├── transformation/   # Data transformation modules
│   ├── integration/      # Dataset integration modules
│   └── validation/       # Data validation modules
│
├── notebooks/            # Exploratory data analysis
│
├── reports/
│   └── figures/          # Generated charts and figures
│
├── logs/                 # Pipeline execution logs
├── tests/                # Project tests
│
├── config.yaml           # Project configuration
├── requirements.txt      # Python dependencies
└── README.md
```

## Technologies

- **Python** – Main programming language.
- **Pandas & NumPy** – Data manipulation and numerical analysis.
- **Requests** – API requests and data extraction.
- **BeautifulSoup** – Web scraping.
- **Matplotlib & Seaborn** – Data visualization.
- **Jupyter Notebook** – Exploratory data analysis.
- **Git & GitHub** – Version control and team collaboration.

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/mennarabee/Egyptian-Food-Price-Monitor.git
cd Egyptian-Food-Price-Monitor
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate

deactivate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the FAO Extraction and Profiling Modules

```bash
python -m src.fao_extraction
python -m src.fao_profiling
```

### 5. Run Tests

```bash
python -m pytest tests -v
```

## Data Management

The project follows a structured data management approach:

- **Raw Data:** Original source data is preserved without modification.
- **Interim Data:** Intermediate datasets generated during processing.
- **Rejected Data:** Records that fail cleaning or validation rules.
- **Final Data:** Cleaned, standardized, and integrated datasets.

Each processing stage produces separate outputs to maintain data traceability and reproducibility.

## Team

**Egyptian Food Price Monitor Team**