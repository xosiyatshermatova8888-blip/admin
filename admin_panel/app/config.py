import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    secret_key: str
    access_token_minutes: int
    admin_username: str
    admin_password: str
    gym_name: str
    db_path: str
    seed_demo_data: bool
    cookie_secure: bool

    @property
    def database_url(self) -> str:
        if self.db_path.startswith(("sqlite:///", "postgresql://", "mysql://")):
            return self.db_path
        path = Path(self.db_path)
        if not path.is_absolute():
            path = BASE_DIR / path
        return f"sqlite:///{path.as_posix()}"

    @property
    def db_file(self) -> Path:
        if self.db_path.startswith("sqlite:///"):
            return BASE_DIR / self.db_path.removeprefix("sqlite:///")
        return Path(self.db_path) if Path(self.db_path).is_absolute() else BASE_DIR / self.db_path

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            secret_key=os.getenv("SECRET_KEY", "change-this-to-a-long-random-string"),
            access_token_minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "10080")),
            admin_username=os.getenv("ADMIN_USERNAME", "admin"),
            admin_password=os.getenv("ADMIN_PASSWORD", "admin123"),
            gym_name=os.getenv("GYM_NAME", "Fitness Zali"),
            db_path=os.getenv("DB_PATH", "gym.db"),
            seed_demo_data=os.getenv("SEED_DEMO_DATA", "true").lower() in ("1", "true", "yes"),
            cookie_secure=os.getenv("COOKIE_SECURE", "false").lower() in ("1", "true", "yes"),
        )


settings = Settings.from_env()