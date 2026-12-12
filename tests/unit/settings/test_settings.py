from collections.abc import Generator
from pathlib import Path

import pytest
from pydantic import ValidationError

from llm_reply_reviewer.settings import Settings, get_settings


@pytest.fixture(autouse=True)
def isolate_and_clear_settings_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Generator[None]:
    # Clear the cached settings before and after the test to prevent
    # cached values from affecting test isolation.
    get_settings.cache_clear()

    # Remove environment variables to prevent external interference.
    for field_name in Settings.model_fields:
        env_var = field_name.upper()
        monkeypatch.delenv(env_var, raising=False)

    # Change to a temp directory to isolate from .env file
    monkeypatch.chdir(tmp_path)

    yield

    get_settings.cache_clear()


def test_reads_llm_api_key_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "dummy_api_key")

    settings = get_settings()

    assert settings.llm_api_key.get_secret_value() == "dummy_api_key"


def test_raises_validation_error_when_llm_api_key_is_missing() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings()

    missing_fields = [
        error["loc"] for error in exc_info.value.errors() if error["type"] == "missing"
    ]

    assert ("llm_api_key",) in missing_fields


def test_reads_llm_api_key_from_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_API_KEY=dummy_api_key\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.llm_api_key.get_secret_value() == "dummy_api_key"


def test_environment_variable_takes_precedence_over_env_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("LLM_API_KEY", "dummy_api_key")

    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_API_KEY=wrong_dummy_api_key\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.llm_api_key.get_secret_value() == "dummy_api_key"


def test_llm_api_key_is_not_exposed_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "dummy_api_key")

    settings = get_settings()

    assert "dummy_api_key" not in repr(settings)
    assert "**********" in repr(settings)
