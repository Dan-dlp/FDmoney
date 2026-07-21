"""FDmoney 全局配置。加载 .env 并提供单例访问。"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent

# 加载 .env
_env_path = ROOT_DIR / "config" / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    # fallback to example
    _example = ROOT_DIR / "config" / ".env.example"
    if _example.exists():
        load_dotenv(_example)


class Settings:
    """全局配置单例"""

    TUSHARE_TOKEN: str = os.getenv("TUSHARE_TOKEN", "")
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", str(ROOT_DIR / "data_cache")))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def ensure_data_dir(cls) -> Path:
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        return cls.DATA_DIR


settings = Settings()
