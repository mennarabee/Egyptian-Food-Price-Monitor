import logging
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

    return logging.getLogger(__name__)


def run_pipeline():
    """
    Execute the complete offline data integration pipeline.
    """

    config = load_config()
    logger = setup_logging(config)

    pipeline_config = config["pipeline"]

    try:
        logger.info(
            "Starting %s Pipeline",
            config["project"]["name"]
        )

        # Step 1: Load local datasets
        logger.info("Loading local datasets...")
        datasets = load_integration_data(config)

        # Step 2: Integrate datasets
        logger.info("Integrating datasets...")
        final_df, integration_report = integrate_datasets(datasets)

        # Step 3: Validate final dataset
        logger.info("Running validation checks...")
        validation_report = validate_dataset(final_df, config)

        failed_checks = validation_report[
            validation_report["status"] == "FAIL"
        ]

        # Step 4: Save reports
        if pipeline_config["save_reports"]:
            logger.info("Saving integration report...")
            save_integration_report(integration_report, config)

            logger.info("Saving validation report...")
            save_validation_report(validation_report, config)
        else:
            logger.info("Report saving is disabled.")

        # Step 5: Handle validation failures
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

        # Step 6: Export final dataset
        if pipeline_config["export_final_dataset"]:
            logger.info("Exporting final dataset...")
            save_final_dataset(final_df, config)
        else:
            logger.info("Final dataset export is disabled.")

        # Step 7: Generate data dictionary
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
