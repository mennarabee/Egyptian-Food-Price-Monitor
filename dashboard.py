from pathlib import Path
import base64
import json
import re

import pandas as pd
from dash import Dash, Input, Output, ctx, dcc, html, dash_table


# =========================================================
# 1. Project paths
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
FINAL_DIR = DATA_DIR / "final"
REJECTED_DIR = DATA_DIR / "rejected"

REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

FINAL_DATASET = FINAL_DIR / "final_dataset.csv"
DATA_DICTIONARY = FINAL_DIR / "data_dictionary.csv"


# =========================================================
# 2. Load data safely
# =========================================================

def load_csv(path):
    """Load a CSV file safely. Return an empty DataFrame if unavailable."""
    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def load_dataset():
    return load_csv(FINAL_DATASET)


df = load_dataset()


def count_files(folder, extension=None):
    """Count files only; exclude folders and .gitkeep placeholders."""
    if not folder.exists():
        return 0

    files = [
        item for item in folder.iterdir()
        if item.is_file() and item.name != ".gitkeep"
    ]

    if extension:
        files = [
            item for item in files
            if item.suffix.lower() == extension.lower()
        ]

    return len(files)


def read_markdown(filename):
    path = REPORTS_DIR / filename

    if not path.exists():
        return f"File not found: {filename}"

    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8-sig")


def dataframe_records(data):
    """Convert a DataFrame to JSON-safe Python records for Dash."""
    if data.empty:
        return []

    # JSON conversion also normalizes NumPy values and missing values.
    return json.loads(data.to_json(orient="records", date_format="iso"))


def read_csv_preview(filename, folder=REPORTS_DIR, limit=100):
    path = folder / filename

    if not path.exists():
        return html.P(
            f"File not found: {filename}",
            style={"color": "#b45309"},
        )

    try:
        data = load_csv(path).head(limit)

        return dash_table.DataTable(
            data=dataframe_records(data),
            columns=[{"name": str(col), "id": str(col)} for col in data.columns],
            page_size=10,
            page_action="native",
            sort_action="native",
            filter_action="native",
            style_table={
                "overflowX": "auto",
                "minWidth": "100%",
            },
            style_cell={
                "textAlign": "left",
                "padding": "10px",
                "fontFamily": 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
                "fontSize": "12px",
                "minWidth": "110px",
                "maxWidth": "260px",
                "whiteSpace": "normal",
                "height": "auto",
            },
            style_header={
                "backgroundColor": "#1e293b",
                "color": "white",
                "fontWeight": "bold",
                "whiteSpace": "normal",
            },
            style_data={
                "backgroundColor": "#ffffff",
                "color": "#334155",
            },
        )

    except Exception as error:
        return html.P(
            f"Could not read {filename}: {error}",
            style={"color": "#b91c1c"},
        )


def image_to_base64(image_path):
    try:
        encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
        return f"data:image/png;base64,{encoded}"
    except OSError:
        return None


def visualization_notes_card():
    """Render visualization notes and resolve local figure images directly.

    Dash Markdown does not reliably resolve relative image paths from a report
    file. Render each local image as a native Dash Img component instead.
    """
    markdown = read_markdown("visualization_notes.md")
    image_pattern = re.compile(r"!\[([^\]]*)\]\((.*?)\)")
    elements = []
    last_end = 0

    for match in image_pattern.finditer(markdown):
        text_before = markdown[last_end:match.start()].strip()
        if text_before:
            elements.append(
                dcc.Markdown(
                    text_before,
                    style={
                        "color": "#475569",
                        "lineHeight": "1.75",
                        "fontSize": "14px",
                        "overflowWrap": "anywhere",
                    },
                )
            )

        alt_text, raw_target = match.groups()
        # Remove an optional Markdown title and angle-bracket URL wrapper.
        target = raw_target.strip().split(' "', 1)[0].strip().strip("<>")
        image_name = target.replace("\\", "/").split("/")[-1]
        image_path = FIGURES_DIR / image_name

        if image_path.is_file():
            image_src = image_to_base64(image_path)
            if image_src:
                elements.append(
                    html.Img(
                        src=image_src,
                        alt=alt_text or image_name,
                        style={
                            "display": "block",
                            "width": "100%",
                            "height": "auto",
                            "maxWidth": "100%",
                            "borderRadius": "8px",
                            "margin": "12px 0 20px",
                        },
                    )
                )
            else:
                elements.append(html.P(f"Could not read figure: {image_name}"))
        else:
            elements.append(
                html.P(
                    f"Figure not found: {image_name}",
                    style={"color": "#b45309", "fontSize": "13px"},
                )
            )

        last_end = match.end()

    remaining = markdown[last_end:].strip()
    if remaining:
        elements.append(
            dcc.Markdown(
                remaining,
                style={
                    "color": "#475569",
                    "lineHeight": "1.75",
                    "fontSize": "14px",
                    "overflowWrap": "anywhere",
                },
            )
        )

    return html.Div(
        [
            html.H3("Visualization Notes", style={"color": COLORS["text"], "marginTop": "0"}),
            *elements,
        ],
        style={**CARD_STYLE, "marginBottom": "20px"},
    )


def find_report_file(patterns):
    """
    Find a report CSV by exact name first, then by a filename pattern.
    This avoids breaking the page if a long filename differs slightly.
    """
    for pattern in patterns:
        exact_path = REPORTS_DIR / pattern
        if exact_path.exists():
            return exact_path

    available_csvs = list(REPORTS_DIR.glob("*.csv"))

    for pattern in patterns:
        normalized = Path(pattern).stem.lower().replace("_", "")
        for candidate in available_csvs:
            candidate_name = candidate.stem.lower().replace("_", "")
            if normalized in candidate_name or candidate_name in normalized:
                return candidate

    return None


# =========================================================
# 3. Styling
# =========================================================

COLORS = {
    "background": "#f4f7fb",
    "sidebar": "#101b33",
    "primary": "#2563eb",
    "text": "#17233b",
    "muted": "#68758d",
    "white": "#ffffff",
    "border": "#e6ebf2",
    "accent": "#eaf1ff",
}

CARD_STYLE = {
    "backgroundColor": COLORS["white"],
    "padding": "24px",
    "borderRadius": "18px",
    "border": f"1px solid {COLORS['border']}",
    "boxShadow": "0 8px 28px rgba(26, 43, 77, 0.055)",
    "minWidth": "0",
}


def metric_card(title, value, description):
    return html.Div(
        [
            html.P(
                title,
                style={
                    "color": COLORS["muted"],
                    "fontSize": "13px",
                    "margin": "0",
                    "fontWeight": "600",
                },
            ),
            html.H2(
                value,
                style={
                    "color": COLORS["text"],
                    "fontSize": "28px",
                    "margin": "10px 0 5px",
                },
            ),
            html.P(
                description,
                style={
                    "color": COLORS["muted"],
                    "fontSize": "12px",
                    "margin": "0",
                },
            ),
        ],
        style=CARD_STYLE,
    )


def section_title(title, subtitle=None):
    elements = [
        html.H2(
            title,
            style={
                "color": COLORS["text"],
                "margin": "0 0 8px",
                "fontSize": "25px",
            },
        )
    ]

    if subtitle:
        elements.append(
            html.P(
                subtitle,
                style={
                    "color": COLORS["muted"],
                    "margin": "0",
                    "lineHeight": "1.6",
                },
            )
        )

    return html.Div(elements, style={"marginBottom": "24px"})


def markdown_card(title, filename):
    return html.Div(
        [
            html.H3(title, style={"color": COLORS["text"], "marginTop": "0"}),
            dcc.Markdown(
                read_markdown(filename),
                style={
                    "color": "#475569",
                    "lineHeight": "1.75",
                    "fontSize": "14px",
                    "overflowWrap": "anywhere",
                },
            ),
        ],
        style={**CARD_STYLE, "marginBottom": "20px"},
    )


def csv_card(title, filename, folder=REPORTS_DIR, limit=100):
    return html.Div(
        [
            html.H3(title, style={"color": COLORS["text"], "marginTop": "0"}),
            read_csv_preview(filename, folder, limit),
        ],
        style={**CARD_STYLE, "marginBottom": "20px"},
    )


def resolved_report_card(title, patterns):
    path = find_report_file(patterns)

    if path is None:
        return html.Div(
            [
                html.H3(title, style={"color": COLORS["text"]}),
                html.P(
                    "This report file was not found in the reports folder.",
                    style={"color": "#b45309"},
                ),
            ],
            style={**CARD_STYLE, "marginBottom": "20px"},
        )

    return csv_card(title, path.name)


# =========================================================
# 4. Dashboard pages
# =========================================================

def overview_page():
    rows = len(df)
    columns = len(df.columns) if not df.empty else 0

    commodities = (
        df["commodity"].nunique()
        if not df.empty and "commodity" in df.columns
        else 0
    )

    figures_count = count_files(FIGURES_DIR, ".png")
    raw_count = count_files(RAW_DIR)
    interim_count = count_files(INTERIM_DIR)
    report_count = count_files(REPORTS_DIR)

    return html.Div(
        [
            section_title(
                "Project Overview",
                "Egyptian Food Price Monitor | Data Wrangling Project",
            ),

            html.Div(
                [
                    metric_card(
                        "Final Dataset Records",
                        f"{rows:,}",
                        "Rows in the final published dataset",
                    ),
                    metric_card(
                        "Dataset Columns",
                        str(columns),
                        "Available fields in the final dataset",
                    ),
                    metric_card(
                        "Commodities",
                        f"{commodities:,}",
                        "Distinct commodities",
                    ),
                    metric_card(
                        "Visualizations",
                        str(figures_count),
                        "Existing project figures",
                    ),
                ],
                className="metrics-grid",
            ),

            html.Div(
                [
                    html.H3(
                        "About the Project",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    html.P(
                        "Egyptian Food Price Monitor is a data wrangling "
                        "project focused on collecting, integrating, cleaning, "
                        "transforming, validating, and publishing food price "
                        "data related to Egypt.",
                        style={"lineHeight": "1.8", "color": "#475569"},
                    ),
                    html.P(
                        "The project integrates food-price observations from "
                        "FAO, economic indicators from the World Bank, and "
                        "geographic information from Wikipedia.",
                        style={"lineHeight": "1.8", "color": "#475569"},
                    ),
                ],
                style={**CARD_STYLE, "marginBottom": "20px"},
            ),

            html.Div(
                [
                    html.H3(
                        "Project Files Summary",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Strong(str(raw_count)),
                                    html.Span(" Raw data files"),
                                ],
                                className="summary-item",
                            ),
                            html.Div(
                                [
                                    html.Strong(str(interim_count)),
                                    html.Span(" Interim data files"),
                                ],
                                className="summary-item",
                            ),
                            html.Div(
                                [
                                    html.Strong(str(report_count)),
                                    html.Span(" Report files"),
                                ],
                                className="summary-item",
                            ),
                            html.Div(
                                [
                                    html.Strong(str(figures_count)),
                                    html.Span(" Figure images"),
                                ],
                                className="summary-item",
                            ),
                        ],
                        className="summary-grid",
                    ),
                ],
                style=CARD_STYLE,
            ),
        ]
    )


def data_sources_page():
    """
    Present all three project sources equally.
    Each source gets the same card structure and visual weight.
    """
    source_definitions = [
        {
            "key": "fao",
            "title": "FAO",
            "full_name": "Food and Agriculture Organization",
            "description": (
                "Provides monthly food-price observations for Egypt. "
                "The collected files are organized by their original measurement "
                "units, alongside the series catalog."
            ),
            "files": [
                "fao_raw_kg.csv",
                "fao_raw_liter.csv",
                "fao_raw_unit.csv",
                "fao_series_catalog.csv",
            ],
        },
        {
            "key": "world_bank",
            "title": "World Bank",
            "full_name": "World Bank Open Data",
            "description": (
                "Provides economic indicators integrated with the food-price "
                "data, including exchange-rate and inflation information."
            ),
            "files": [
                "world_bank_exchange_rates",
                "world_bank_exchange_rate",
                "world_bank_inflation",
            ],
        },
        {
            "key": "wikipedia",
            "title": "Wikipedia",
            "full_name": "Wikipedia — Governorate Information",
            "description": (
                "Provides geographic and governorate-related information "
                "used in the project's geographic integration."
            ),
            "files": [
                "wikipedia_governorates",
            ],
        },
    ]

    manifest = load_csv(RAW_DIR / "MANIFEST.csv")

    file_column = None
    if not manifest.empty:
        file_column = next(
            (
                col for col in manifest.columns
                if str(col).strip().lower() in {"file", "filename", "file_name"}
            ),
            None,
        )

    source_cards = []

    for source in source_definitions:
        matching_files = []

        # Match the source's expected raw files against files actually present.
        for expected in source["files"]:
            expected_lower = expected.lower()

            candidates = [
                item for item in RAW_DIR.iterdir()
                if item.is_file()
                and item.name != ".gitkeep"
                and (
                    item.name.lower() == expected_lower
                    or (
                        not expected_lower.endswith((".csv", ".json", ".xlsx"))
                        and expected_lower in item.stem.lower()
                    )
                )
            ]

            for candidate in candidates:
                if candidate not in matching_files:
                    matching_files.append(candidate)

        file_list = (
            html.Ul(
                [
                    html.Li(
                        item.name,
                        style={
                            "color": "#475569",
                            "fontSize": "13px",
                            "marginBottom": "7px",
                            "overflowWrap": "anywhere",
                        },
                    )
                    for item in matching_files
                ],
                style={"paddingLeft": "19px", "marginBottom": "12px"},
            )
            if matching_files
            else html.P(
                "No matching raw files were found.",
                style={"color": "#b45309", "fontSize": "13px"},
            )
        )

        source_cards.append(
            html.Div(
                [
                    html.Div(
                        source["title"],
                        style={
                            "display": "inline-block",
                            "backgroundColor": COLORS["accent"],
                            "color": COLORS["primary"],
                            "padding": "6px 12px",
                            "borderRadius": "20px",
                            "fontSize": "12px",
                            "fontWeight": "bold",
                            "marginBottom": "12px",
                        },
                    ),
                    html.H3(
                        source["full_name"],
                        style={
                            "color": COLORS["text"],
                            "fontSize": "17px",
                            "lineHeight": "1.4",
                            "margin": "0 0 10px",
                        },
                    ),
                    html.P(
                        source["description"],
                        style={
                            "color": "#475569",
                            "fontSize": "13px",
                            "lineHeight": "1.7",
                            "minHeight": "88px",
                        },
                    ),
                    html.Div(
                        [
                            html.Strong(
                                f"Raw files ({len(matching_files)})",
                                style={
                                    "color": COLORS["text"],
                                    "fontSize": "13px",
                                },
                            ),
                            file_list,
                        ],
                        style={
                            "borderTop": f"1px solid {COLORS['border']}",
                            "paddingTop": "13px",
                            "marginTop": "8px",
                        },
                    ),
                ],
                style={
                    **CARD_STYLE,
                    "height": "100%",
                    "display": "flex",
                    "flexDirection": "column",
                },
            )
        )

    # Show the complete source manifest so the source records remain visible,
    # rather than hiding the supporting sources behind an FAO-only filter.
    manifest_section = html.Div(
        [
            html.H3(
                "Raw Data Manifest",
                style={"color": COLORS["text"], "marginTop": "0"},
            ),
            html.P(
                "Manifest entries for the raw files collected from all project sources.",
                style={"color": COLORS["muted"]},
            ),
            read_csv_preview("MANIFEST.csv", RAW_DIR, limit=200),
        ],
        style={**CARD_STYLE, "marginTop": "20px"},
    )

    return html.Div(
        [
            section_title(
                "Data Sources",
                "The project combines three data sources. Each source and its "
                "raw files are presented below.",
            ),

            html.Div(
                source_cards,
                className="source-grid",
            ),

            manifest_section,

            html.Div(
                [
                    html.H3(
                        "Source Evaluations",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    html.P(
                        "Evaluation reports for the three sources used in the project.",
                        style={
                            "color": COLORS["muted"],
                            "fontSize": "13px",
                            "lineHeight": "1.6",
                        },
                    ),
                    html.Details(
                        [
                            html.Summary(
                                "FAO Source Evaluation",
                                style={"cursor": "pointer", "fontWeight": "700", "padding": "12px 0"},
                            ),
                            dcc.Markdown(
                                read_markdown("source_evaluation.md"),
                                style={
                                    "color": "#475569",
                                    "lineHeight": "1.75",
                                    "fontSize": "14px",
                                    "overflowWrap": "anywhere",
                                },
                            ),
                        ],
                        open=False,
                        style={"borderBottom": "1px solid #e2e8f0"},
                    ),
                    html.Details(
                        [
                            html.Summary(
                                "World Bank Source Evaluation",
                                style={"cursor": "pointer", "fontWeight": "700", "padding": "12px 0"},
                            ),
                            dcc.Markdown(
                                read_markdown("world_bank_source_evaluation.md"),
                                style={
                                    "color": "#475569",
                                    "lineHeight": "1.75",
                                    "fontSize": "14px",
                                    "overflowWrap": "anywhere",
                                },
                            ),
                        ],
                        open=False,
                        style={"borderBottom": "1px solid #e2e8f0"},
                    ),
                    html.Details(
                        [
                            html.Summary(
                                "Wikipedia Source Evaluation",
                                style={"cursor": "pointer", "fontWeight": "700", "padding": "12px 0"},
                            ),
                            dcc.Markdown(
                                read_markdown("wikipedia_source_evaluation.md"),
                                style={
                                    "color": "#475569",
                                    "lineHeight": "1.75",
                                    "fontSize": "14px",
                                    "overflowWrap": "anywhere",
                                },
                            ),
                        ],
                        open=False,
                        style={"borderBottom": "1px solid #e2e8f0"},
                    ),
                ],
                style={**CARD_STYLE, "marginTop": "20px"},
            ),
        ]
    )


def dataset_page():
    if df.empty:
        return html.Div(
            "Final dataset is not available. Run the project pipeline first.",
            style={"color": "#b45309"},
        )

    return html.Div(
        [
            section_title(
                "Final Dataset",
                f"Full dataset preview: {len(df):,} records and "
                f"{len(df.columns)} columns.",
            ),

            html.Div(
                [
                    html.P(
                        "Search, filter, and sort the dataset. Use the page "
                        "controls to browse records.",
                        style={"color": COLORS["muted"]},
                    ),
                    dash_table.DataTable(
                        data=dataframe_records(df),
                        columns=[
                            {"name": str(col), "id": str(col)}
                            for col in df.columns
                        ],
                        page_size=15,
                        page_action="native",
                        sort_action="native",
                        filter_action="native",
                        fixed_rows={"headers": True},
                        style_table={
                            "overflowX": "auto",
                            "maxHeight": "650px",
                            "overflowY": "auto",
                        },
                        style_cell={
                            "textAlign": "left",
                            "padding": "10px",
                            "fontSize": "12px",
                            "minWidth": "120px",
                            "maxWidth": "260px",
                            "whiteSpace": "normal",
                            "height": "auto",
                        },
                        style_header={
                            "backgroundColor": "#1e293b",
                            "color": "white",
                            "fontWeight": "bold",
                        },
                        style_data={
                            "backgroundColor": "white",
                            "color": "#334155",
                        },
                    ),
                ],
                style=CARD_STYLE,
            ),

            html.Div(
                [
                    html.H3(
                        "Data Dictionary",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    read_csv_preview(
                        DATA_DICTIONARY.name,
                        FINAL_DIR,
                        limit=200,
                    ),
                ],
                style={**CARD_STYLE, "marginTop": "20px"},
            ),
        ]
    )


def visualizations_page():
    if not FIGURES_DIR.exists():
        return html.Div(
            "Figures folder not found.",
            style={"color": "#b45309"},
        )

    images = sorted(FIGURES_DIR.glob("*.png"))

    if not images:
        return html.Div(
            "No visualization images found.",
            style={"color": COLORS["muted"]},
        )

    cards = []

    for image_path in images:
        image_src = image_to_base64(image_path)

        if image_src:
            cards.append(
                html.Div(
                    [
                        html.H4(
                            image_path.stem.replace("_", " ").title(),
                            style={
                                "color": COLORS["text"],
                                "marginTop": "0",
                                "fontSize": "15px",
                            },
                        ),
                        html.Img(
                            src=image_src,
                            alt=image_path.stem.replace("_", " "),
                            style={
                                "width": "100%",
                                "height": "auto",
                                "borderRadius": "8px",
                                "display": "block",
                            },
                        ),
                    ],
                    style=CARD_STYLE,
                )
            )

    return html.Div(
        [
            section_title(
                "Visualizations",
                f"Existing pipeline figures ({len(cards)} images). "
                "These are displayed directly from reports/figures.",
            ),
            html.Div(cards, className="figures-grid"),
            visualization_notes_card(),
        ]
    )


def data_quality_page():
    return html.Div(
        [
            section_title(
                "Data Quality",
                "Cleaning decisions, quality reports, and rejected records.",
            ),

            markdown_card(
                "Data Quality Report",
                "data_quality_report.md",
            ),

            markdown_card(
                "Cleaning Policies",
                "cleaning_policies.md",
            ),

            csv_card(
                "Cleaning Changelog",
                "cleaning_changelog.csv",
            ),

            csv_card(
                "Rejected Rows",
                "rejected_rows.csv",
                REJECTED_DIR,
            ),

            csv_card(
                "Outlier Review",
                "outlier_review.csv",
            ),

            resolved_report_card(
                "Duplicate Conflict Review",
                [
                    "duplicate_conflict_review.csv",
                    "duplicate_conflict_reviews.csv",
                    "duplicate_conflict",
                ],
            ),

            csv_card(
                "Column Data Types",
                "column_dtypes.csv",
            ),

            csv_card(
                "File Profile",
                "file_profile.csv",
            ),

            csv_card(
                "Series Profile",
                "series_profile.csv",
            ),
        ]
    )


def integration_page():
    return html.Div(
        [
            section_title(
                "Integration & Validation",
                "Reports describing the integration process and validation results.",
            ),

            markdown_card(
                "Integration Report",
                "integration_report.md",
            ),

            markdown_card(
                "Validation Report",
                "validation_report.md",
            ),
        ]
    )


def documentation_page():
    readme_path = BASE_DIR / "README.md"
    schedule_path = BASE_DIR / "schedule.md"

    readme_text = (
        readme_path.read_text(encoding="utf-8")
        if readme_path.exists()
        else "README.md not found."
    )

    schedule_text = (
        schedule_path.read_text(encoding="utf-8")
        if schedule_path.exists()
        else "schedule.md not found."
    )

    return html.Div(
        [
            section_title(
                "Documentation",
                "Project documentation and supporting reference files.",
            ),

            html.Div(
                [
                    html.H3(
                        "README",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    dcc.Markdown(
                        readme_text,
                        style={
                            "lineHeight": "1.75",
                            "overflowWrap": "anywhere",
                        },
                    ),
                ],
                style={**CARD_STYLE, "marginBottom": "20px"},
            ),

            html.Div(
                [
                    html.H3(
                        "Project Schedule",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    dcc.Markdown(
                        schedule_text,
                        style={"lineHeight": "1.75"},
                    ),
                ],
                style={**CARD_STYLE, "marginBottom": "20px"},
            ),

            html.Div(
                [
                    html.H3(
                        "Data Dictionary",
                        style={"color": COLORS["text"], "marginTop": "0"},
                    ),
                    read_csv_preview(
                        DATA_DICTIONARY.name,
                        FINAL_DIR,
                        limit=200,
                    ),
                ],
                style=CARD_STYLE,
            ),
        ]
    )


# =========================================================
# 5. Navigation
# =========================================================

NAV_ITEMS = [
    ("overview", "Overview"),
    ("sources", "Data Source"),
    ("dataset", "Final Dataset"),
    ("visualizations", "Visualizations"),
    ("quality", "Data Quality"),
    ("integration", "Integration & Validation"),
    ("documentation", "Documentation"),
]


def navigation_button(page_id, label):
    return html.Button(
        label,
        id=f"nav-{page_id}",
        n_clicks=0,
        className="nav-button",
        style={
            "width": "100%",
            "padding": "13px 15px",
            "marginBottom": "7px",
            "border": "none",
            "borderRadius": "8px",
            "backgroundColor": "transparent",
            "color": "#cbd5e1",
            "textAlign": "left",
            "fontSize": "14px",
            "cursor": "pointer",
        },
    )


# =========================================================
# 6. Dash application
# =========================================================

app = Dash(__name__)
app.title = "Egyptian Food Price Monitor"

# Responsive styling without creating a separate CSS file.
app.index_string = """
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            :root {
                --ink: #17233b;
                --muted: #68758d;
                --line: #e6ebf2;
                --surface: #ffffff;
                --canvas: #f4f7fb;
                --blue: #2563eb;
                --blue-soft: #eaf1ff;
                --teal: #0f9f91;
            }
            * { box-sizing: border-box; }
            html { scroll-behavior: smooth; }
            body {
                margin: 0;
                background: var(--canvas);
                color: var(--ink);
                font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                -webkit-font-smoothing: antialiased;
            }
            button, input, select { font: inherit; }
            button { transition: background .2s ease, color .2s ease, transform .2s ease, box-shadow .2s ease; }
            button:focus-visible, summary:focus-visible {
                outline: 3px solid rgba(37, 99, 235, .3);
                outline-offset: 3px;
            }
            ::selection { background: #dbeafe; color: #17233b; }
            ::-webkit-scrollbar { width: 9px; height: 9px; }
            ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 20px; }
            ::-webkit-scrollbar-track { background: transparent; }

            #dashboard-layout { background: var(--canvas); }
            #project-sidebar {
                background: linear-gradient(180deg, #14213d 0%, #101b33 55%, #0c172d 100%) !important;
                box-shadow: 8px 0 30px rgba(15, 29, 55, .08);
                position: sticky;
                top: 0;
                height: 100vh;
                overflow-y: auto;
            }
            #project-sidebar h2 { letter-spacing: .08em !important; }
            #project-sidebar .nav-button {
                border: 1px solid transparent !important;
                border-radius: 11px !important;
                padding: 12px 14px !important;
                color: #c3cde0 !important;
                font-weight: 550;
                letter-spacing: .01em;
            }
            #project-sidebar .nav-button:hover {
                background: rgba(255,255,255,.09) !important;
                color: #fff !important;
                transform: translateX(3px);
            }
            #project-sidebar .nav-button:active { transform: translateX(1px); }

            #dashboard-layout > div:last-child { min-width: 0; }
            #dashboard-layout > div:last-child > div:first-child {
                position: sticky;
                top: 0;
                z-index: 10;
                box-shadow: 0 5px 22px rgba(26, 43, 77, .035);
                backdrop-filter: blur(12px);
            }
            #dashboard-layout > div:last-child > div:first-child h2 {
                font-weight: 750;
                letter-spacing: -.035em;
            }
            #page-content { max-width: 1700px; margin: 0 auto; }
            #page-content h2 { font-weight: 750; letter-spacing: -.04em; }
            #page-content h3, #page-content h4 { font-weight: 720; letter-spacing: -.02em; }
            #page-content p { overflow-wrap: anywhere; }

            .metrics-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 18px;
                margin-bottom: 28px;
            }
            .metrics-grid > div {
                position: relative;
                overflow: hidden;
                min-height: 145px;
                border-radius: 18px !important;
                box-shadow: 0 8px 28px rgba(26, 43, 77, .055) !important;
                transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease;
            }
            .metrics-grid > div:before {
                content: "";
                position: absolute;
                inset: 0 auto 0 0;
                width: 4px;
                background: linear-gradient(180deg, var(--blue), var(--teal));
            }
            .metrics-grid > div:hover,
            .source-grid > div:hover,
            .figures-grid > div:hover,
            #page-content > div[style*="box-shadow"]:hover {
                transform: translateY(-3px);
                box-shadow: 0 15px 36px rgba(26, 43, 77, .09) !important;
                border-color: #d5dfed !important;
            }
            .metrics-grid h2 { font-weight: 780 !important; letter-spacing: -.045em; }

            .source-grid {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 18px;
            }
            .source-grid > div { border-radius: 18px !important; transition: .22s ease; }
            .figures-grid {
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 20px;
                margin-bottom: 24px;
            }
            .figures-grid > div {
                border-radius: 18px !important;
                overflow: hidden;
                transition: .22s ease;
            }
            .figures-grid img { border: 1px solid #edf1f6; border-radius: 12px !important; }
            .summary-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 12px;
            }
            .summary-item {
                background: linear-gradient(145deg, #f8faff, #f2f6fc);
                border: 1px solid var(--line);
                border-radius: 13px;
                padding: 16px;
                color: var(--muted);
                font-size: 13px;
                transition: transform .2s ease, border-color .2s ease;
            }
            .summary-item:hover { transform: translateY(-2px); border-color: #cbdaf3; }
            .summary-item strong {
                display: block;
                color: var(--ink);
                font-size: 24px;
                font-weight: 750;
                margin-bottom: 5px;
            }
            .dash-table-container { overflow: hidden; }
            details summary { color: var(--ink); transition: color .2s ease; }
            details summary:hover { color: var(--blue); }
            a { color: var(--blue); }

            @media (max-width: 1100px) {
                .source-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
                .metrics-grid, .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            }
            @media (max-width: 700px) {
                #dashboard-layout { flex-direction: column !important; }
                #project-sidebar {
                    position: relative;
                    width: 100% !important;
                    min-width: 0 !important;
                    height: auto;
                    min-height: auto !important;
                    padding: 14px !important;
                }
                #project-sidebar .nav-button {
                    width: auto !important;
                    display: inline-block !important;
                    margin: 4px !important;
                    padding: 10px 12px !important;
                }
                #dashboard-layout > div:last-child > div:first-child {
                    position: relative;
                    padding: 18px 20px !important;
                }
                #page-content { padding: 0 16px 24px !important; }
                .metrics-grid, .summary-grid, .source-grid, .figures-grid {
                    grid-template-columns: 1fr;
                    gap: 14px;
                }
                .metrics-grid > div { min-height: 125px; }
            }
            @media (prefers-reduced-motion: reduce) {
                *, *:before, *:after {
                    scroll-behavior: auto !important;
                    transition-duration: .01ms !important;
                    animation-duration: .01ms !important;
                }
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""


sidebar = html.Div(
    [
        html.Div(
            [
                html.H2(
                    "EFPM",
                    style={
                        "color": "white",
                        "margin": "0 0 5px",
                        "fontSize": "27px",
                        "letterSpacing": "1px",
                    },
                ),
                html.P(
                    "Egyptian Food Price Monitor",
                    style={
                        "color": "#94a3b8",
                        "fontSize": "12px",
                        "margin": "0",
                        "lineHeight": "1.5",
                    },
                ),
            ],
            style={
                "padding": "15px 15px 25px",
                "borderBottom": "1px solid #334155",
                "marginBottom": "20px",
            },
        ),

        html.P(
            "PROJECT MENU",
            style={
                "color": "#64748b",
                "fontSize": "11px",
                "fontWeight": "bold",
                "paddingLeft": "15px",
                "letterSpacing": "1px",
            },
        ),

        *[
            navigation_button(page_id, label)
            for page_id, label in NAV_ITEMS
        ],

        html.Div(
            [
                html.P(
                    "Data Wrangling Project",
                    style={"color": "#94a3b8", "fontSize": "11px"},
                ),
                html.P(
                    "2026",
                    style={"color": "#64748b", "fontSize": "11px"},
                ),
            ],
            style={"margin": "30px 15px 10px"},
        ),
    ],
    id="project-sidebar",
    style={
        "width": "245px",
        "minWidth": "245px",
        "backgroundColor": COLORS["sidebar"],
        "padding": "20px 15px",
        "minHeight": "100vh",
        "alignSelf": "stretch",
    },
)


app.layout = html.Div(
    [
        sidebar,

        html.Div(
            [
                html.Div(
                    [
                        html.H2(
                            "Egyptian Food Price Monitor",
                            style={
                                "color": COLORS["text"],
                                "margin": "0",
                                "fontSize": "23px",
                            },
                        ),
                        html.P(
                            "Project Showcase Dashboard",
                            style={
                                "color": COLORS["muted"],
                                "margin": "5px 0 0",
                                "fontSize": "13px",
                            },
                        ),
                    ],
                    style={
                        "backgroundColor": "white",
                        "padding": "22px 30px",
                        "borderBottom": f"1px solid {COLORS['border']}",
                        "marginBottom": "25px",
                    },
                ),

                html.Div(
                    id="page-content",
                    children=overview_page(),
                    style={"padding": "0 30px 30px"},
                ),
            ],
            style={
                "flex": "1",
                "minWidth": "0",
                "backgroundColor": COLORS["background"],
            },
        ),
    ],
    id="dashboard-layout",
    style={
        "display": "flex",
        "alignItems": "stretch",
        "fontFamily": 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
        "minHeight": "100vh",
        "margin": "0",
    },
)


# =========================================================
# 7. Page navigation callback
# =========================================================

@app.callback(
    Output("page-content", "children"),
    [Input(f"nav-{page_id}", "n_clicks") for page_id, _ in NAV_ITEMS],
)
def change_page(*_clicks):
    pages = {
        "nav-overview": overview_page,
        "nav-sources": data_sources_page,
        "nav-dataset": dataset_page,
        "nav-visualizations": visualizations_page,
        "nav-quality": data_quality_page,
        "nav-integration": integration_page,
        "nav-documentation": documentation_page,
    }

    triggered = ctx.triggered_id

    if triggered in pages:
        return pages[triggered]()

    return overview_page()


# =========================================================
# 8. Run application
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)
