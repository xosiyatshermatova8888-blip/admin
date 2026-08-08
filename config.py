import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: tuple[int, ...]
    db_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.getenv("BOT_TOKEN", "")
        admin_ids = tuple(
            int(x)
            for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",")
            if x.strip().isdigit()
        )
        db_url = os.getenv("DB_URL", "sqlite+aiosqlite:///admin_crm.db")
        return cls(bot_token=token, admin_ids=admin_ids, db_url=db_url)


settings = Settings.from_env()