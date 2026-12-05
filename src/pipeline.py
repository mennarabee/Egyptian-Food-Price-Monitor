import logging
import time
import yaml
from src.integration import (
    load_integration_data,
    integrate_datasets,
    save_integration_report,
    save_final_dataset,
    save_data_dictionary,
)

from src.validation import (
    validate_dataset,
    save_validation_report,
)
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOGS_DIR = PROJECT_ROOT / "logs"
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


class UTCFormatter(logging.Formatter):
    """Format log timestamps in UTC and label them explicitly."""

    converter = time.gmtime

    def formatTime(self, record, datefmt=None):
        return f"{super().formatTime(record, datefmt)} UTC"


def load_config():
    """
    Load project configuration from config.yaml.
    """

    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config

def setup_logging(config=None):
    """
    Configure pipeline logging using config.yaml.
    """

    if config is None:
        config = load_config()

    logging_config = config["logging"]

    logs_dir = PROJECT_ROOT / config["paths"]["logs"]
    logs_dir.mkdir(parents=True, exist_ok=True)

    log_file = logs_dir / logging_config["file"]

    handlers = []

    if logging_config["file_enabled"]:
        handlers.append(
            logging.FileHandler(log_file, encoding="utf-8")
        )

    if logging_config["console"]:
        handlers.append(logging.StreamHandler())

    logging.basicConfig(
        level=getattr(logging, logging_config["level"].upper()),
        format=logging_config["format"],
        handlers=handlers,
        force=True,
    )

    formatter = UTCFormatter(logging_config["format"])
    for handler in logging.getLogger().handlers:
        handler.setFormatter(formatter)

    return logging.getLogger(__name__)


def run_pipeline():
    """
    Rebuild the project outputs offline from saved raw source files.
    """

    config = load_config()
    logger = setup_logging(config)

    pipeline_config = config["pipeline"]

    try:
        logger.info(
            "Starting %s Pipeline",
            config["project"]["name"]
        )

        # Rebuild source-derived inputs from local snapshots only.
        logger.info("Profiling saved raw FAO inputs...")
        from src.fao_profiling import main as profile_fao_data

        profile_fao_data()

        logger.info("Rebuilding governorates from saved Wikipedia HTML...")
        from src.wikipedia_scraper import process_cached_page

        governorates_df = process_cached_page()

        logger.info("Rebuilding FAO series metadata and market review...")
        from src.text_processing import main as process_fao_series

        _, market_review_df = process_fao_series()

        logger.info("Rebuilding World Bank indicators from saved raw JSON...")
        from src.world_bank_api import process_saved_data

        indicator_data = process_saved_data()

        # Run existing cleaning and transformation implementations on this run's data.
        logger.info("Cleaning saved raw FAO observations...")
        from src.cleaning import main as clean_fao_data

        cleaned_df = clean_fao_data()

        logger.info("Transforming current cleaned observations...")
        from src.transformation import transform_data

        monthly_df = transform_data(cleaned_df)

        # Pass current-run frames directly to integration; do not reload stale CSVs.
        logger.info("Preparing current-run integration inputs...")
        datasets = load_integration_data(
            config,
            generated_data={
                "monthly_prices": monthly_df,
                "cleaned_prices": cleaned_df,
                "governorates": governorates_df,
                "market_review": market_review_df,
                "inflation": indicator_data["inflation"],
                "exchange_rate": indicator_data["exchange_rate"],
            },
        )

        # Integrate, validate, and publish the newly generated datasets.
        logger.info("Integrating datasets...")
        final_df, integration_report = integrate_datasets(datasets)

        logger.info("Running validation checks...")
        validation_report = validate_dataset(final_df, config)

        failed_checks = validation_report[
            validation_report["status"] == "FAIL"
        ]

        if pipeline_config["save_reports"]:
            logger.info("Saving integration report...")
            save_integration_report(integration_report, config)

            logger.info("Saving validation report...")
            save_validation_report(validation_report, config)
        else:
            logger.info("Report saving is disabled.")

        if not failed_checks.empty:

            logger.warning(
                "Validation failed. "
                f"Failed checks: {len(failed_checks)}"
            )

            if pipeline_config["fail_on_validation_errors"]:
                raise ValueError(
                    "Dataset validation failed. Pipeline stopped."
                )

            logger.warning(
                "Continuing despite validation failures "
                "because fail_on_validation_errors is disabled."
            )

        else:
            logger.info("All validation checks passed.")

            logger.info("Generating visualization outputs...")
            from src.visualization import generate_visualizations

            generate_visualizations(
                monthly_df=datasets["monthly_prices"],
                cleaned_df=datasets["cleaned_prices"],
                integration_report=integration_report,
            )

        if pipeline_config["export_final_dataset"]:
            logger.info("Exporting final dataset...")
            save_final_dataset(final_df, config)
        else:
            logger.info("Final dataset export is disabled.")

        if pipeline_config["generate_data_dictionary"]:
            logger.info("Generating data dictionary...")
            save_data_dictionary(final_df, config)
        else:
            logger.info("Data dictionary generation is disabled.")

        logger.info("Pipeline completed successfully.")

        return final_df

    except Exception:
        logger.exception("Pipeline execution failed.")
        raise
    
if __name__ == "__main__":
    run_pipeline()
