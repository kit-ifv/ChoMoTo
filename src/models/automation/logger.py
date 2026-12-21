import logging
from datetime import datetime
from pathlib import Path


def setup_logger(
    name: str = "SimpleEstimator", project_name: str = None, project_path: Path = None, level=logging.INFO
) -> logging.Logger:
    """
    Setup a logger for the estimator.

    Args:
        name: Logger name
        project_name: Name of the project (for log file naming)
        project_path: Path to the ChoMoTo folder. If provided with project_name, creates log file.
        level: Logging level (default: INFO)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_format = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # File handler (optional) - only if project_path and project_name are provided
    if project_path and project_name:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"{project_name}_{timestamp}.log"
        logs_dir = project_path / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        log_file = logs_dir / log_filename
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_format = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)

        logger.info(f"Log file created: {log_file}")

    return logger
