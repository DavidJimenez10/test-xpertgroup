"""
Configuration module for the Technical Proposal Generator System.
Uses Pydantic Settings to validate and type environment variables.
"""

from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Agent Interaction Configuration
    max_feedback_iterations: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of feedback iterations for agents",
    )

    # Prompt Paths Configuration
    prompts_base_path: Path = Field(
        default=Path("prompts"),
        description="Base directory for prompt templates",
    )

    problem_definer_prompt_path: Path = Field(
        default=Path("prompts/v1/problem_definer_prompt.txt"),
        description="Path to Problem Definer agent prompt template",
    )

    technical_solver_prompt_path: Path = Field(
        default=Path("prompts/v1/technical_solver_prompt.txt"),
        description="Path to Technical Solver agent prompt template",
    )

    formatter_prompt_path: Path = Field(
        default=Path("prompts/v1/formatter_prompt.txt"),
        description="Path to Formatter agent prompt template",
    )

    # Logging Configuration
    logs_path: Path = Field(
        default=Path("logs"),
        description="Directory for log files",
    )

    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )

    # LLM Configuration (optional, can be overridden by environment)
    llm_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Default temperature for LLM responses",
    )

    llm_model: Optional[str] = Field(
        default=None,
        description="LLM model identifier (overrides default if set)",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate that log_level is a valid logging level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(
                f"Invalid log_level: {v}. Must be one of {valid_levels}"
            )
        return v_upper

    @field_validator("prompts_base_path", "logs_path")
    @classmethod
    def validate_paths(cls, v: Path) -> Path:
        """Ensure paths are Path objects."""
        return Path(v)


# Global settings instance
settings = Settings()
