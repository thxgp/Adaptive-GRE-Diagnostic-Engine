import base64
import logging
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache

logger = logging.getLogger(__name__)

# Resolve .env from project root (one level above backend/)
_env_path = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    openrouter_api_key: str
    mongodb_uri: str = "mongodb://localhost:27017"
    database_name: str = "adaptive_diagnostic"
    llm_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    
    # CORS
    allowed_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    
    # Clerk Authentication
    clerk_publishable_key: str = ""
    clerk_secret_key: str = ""

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated origins into a list."""
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def clerk_frontend_api(self) -> str:
        """Extract Clerk frontend API from publishable key (base64 encoded)."""
        if not self.clerk_publishable_key:
            return ""
        try:
            # Handle common pk_ prefix
            key_part = self.clerk_publishable_key
            if "_" in key_part:
                # Key format is pk_test_BASE64... or pk_live_BASE64...
                # We need the last part
                key_part = key_part.split("_")[-1]
            
            # Add padding if needed
            padding = 4 - len(key_part) % 4
            if padding != 4:
                key_part += "=" * padding
            
            decoded = base64.b64decode(key_part).decode("utf-8")
            # The decoded string usually looks like: account_domain$
            # We want the account_domain part
            return decoded.split("$")[0]
        except Exception as e:
            logger.warning("Error decoding Clerk key: %s", e)
            return ""

    @property
    def clerk_jwks_url(self) -> str:
        """Get JWKS URL for JWT verification."""
        frontend_api = self.clerk_frontend_api
        if not frontend_api:
            return ""
        return f"https://{frontend_api}/.well-known/jwks.json"

    model_config = {
        "env_file": str(_env_path),
        "env_file_encoding": "utf-8",
    }


@lru_cache()
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
