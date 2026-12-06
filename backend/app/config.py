import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_port: int
    app_env: str


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = env if env is not None else os.environ

    database_url = source.get("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError(
            "FATAL CONFIG ERROR: DATABASE_URL is missing. "
            "Set DATABASE_URL (e.g. postgresql://user:pass@db:5432/bitebox)."
        )
    if not (
        database_url.startswith("postgresql://")
        or database_url.startswith("postgres://")
    ):
        raise ValueError(
            "FATAL CONFIG ERROR: DATABASE_URL is malformed. "
            "It must start with 'postgresql://' or 'postgres://'."
        )

    raw_port = source.get("APP_PORT", "8000").strip()
    try:
        app_port = int(raw_port)
    except ValueError as exc:
        raise ValueError(
            f"FATAL CONFIG ERROR: APP_PORT '{raw_port}' must be an integer."
        ) from exc

    if not (1 <= app_port <= 65535):
        raise ValueError(
            f"FATAL CONFIG ERROR: APP_PORT {app_port} must be between 1 and 65535."
        )

    app_env = source.get("APP_ENV", "development").strip().lower()
    if app_env not in {"development", "test", "production"}:
        raise ValueError(
            f"FATAL CONFIG ERROR: APP_ENV '{app_env}' must be development, test, or production."
        )

    return Settings(
        database_url=database_url,
        app_port=app_port,
        app_env=app_env,
    )
