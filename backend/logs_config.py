"""
Logging configuration for the Technical Proposal Generator System.
Implements flat-file logging for agent thoughts and state transitions.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from backend.config import settings


def setup_logging(
    log_file: Optional[Path] = None,
    log_level: Optional[str] = None,
    log_format: Optional[str] = None,
) -> logging.Logger:
    """
    Configure logging to both console and flat file.

    Args:
        log_file: Path to log file. Defaults to logs/agent_<timestamp>.log
        log_level: Logging level. Defaults to settings.log_level
        log_format: Custom log format. Uses default if not provided

    Returns:
        Configured logger instance
    """
    # Use settings defaults if not provided
    if log_level is None:
        log_level = settings.log_level

    if log_file is None:
        # Create logs directory if it doesn't exist
        logs_dir = Path(settings.logs_path)
        logs_dir.mkdir(parents=True, exist_ok=True)

        # Generate log filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = logs_dir / f"agent_{timestamp}.log"

    # Default log format: timestamp [level] module:message
    if log_format is None:
        log_format = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
        date_format = "%Y-%m-%d %H:%M:%S"
    else:
        date_format = None

    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level))

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(log_format, datefmt=date_format)

    # File handler - writes to flat file
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(getattr(logging, log_level))
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Console handler - writes to stdout
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    logger.info(f"Logging initialized. File: {log_file}")
    logger.info(f"Log level: {log_level}")

    return logger


def get_agent_logger(agent_name: str) -> logging.Logger:
    """
    Get a logger instance for a specific agent.

    Args:
        agent_name: Name of the agent (e.g., 'problem_definer', 'technical_solver')

    Returns:
        Logger instance with the agent name
    """
    return logging.getLogger(f"agent.{agent_name}")


def log_state_transition(
    logger: logging.Logger,
    from_state: str,
    to_state: str,
    context: Optional[dict] = None,
) -> None:
    """
    Log a state transition in the LangGraph workflow.

    Args:
        logger: Logger instance to use
        from_state: Source state name
        to_state: Destination state name
        context: Optional context data to log
    """
    log_message = f"State transition: {from_state} -> {to_state}"
    if context:
        log_message += f" | Context: {context}"
    logger.info(log_message)


def log_agent_thought(
    logger: logging.Logger,
    agent_name: str,
    thought: str,
    thought_type: str = "reasoning",
) -> None:
    """
    Log an agent's internal thought process.

    Args:
        logger: Logger instance to use
        agent_name: Name of the agent
        thought: The thought content
        thought_type: Type of thought (reasoning, decision, question, etc.)
    """
    logger.info(f"[{agent_name}] ({thought_type}) {thought}")


# Initialize logging on module import
# This ensures logs are available from the start
def initialize_default_logging() -> logging.Logger:
    """
    Initialize logging with default settings.
    Called automatically when the module is imported.
    """
    return setup_logging()
