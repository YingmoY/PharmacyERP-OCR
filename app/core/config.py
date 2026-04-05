from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """项目配置，支持通过环境变量覆盖。"""

    PROJECT_NAME: str = "PharmacyERP-OCR"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    # AI 大模型配置
    AI_MODEL_ENABLED: bool = False
    AI_MODEL_ENDPOINT: str = ""
    AI_MODEL_API_KEY: str = ""
    AI_MODEL_NAME: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
