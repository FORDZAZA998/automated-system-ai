import os
import re
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from dotenv import load_dotenv, set_key

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

def _load_project_env():
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=True)

def _substitute_env_vars(data: Any) -> Any:
    if isinstance(data, dict):
        return {k: _substitute_env_vars(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [_substitute_env_vars(item) for item in data]
    elif isinstance(data, str):
        # Match pattern ${VAR_NAME} or ${VAR_NAME:default}
        pattern = re.compile(r"\$\{([A-Za-z0-9_]+)(?::([^}]*))?\}")
        def replace(match):
            var_name = match.group(1)
            default = match.group(2) if match.group(2) is not None else ""
            return os.environ.get(var_name, default)
        return pattern.sub(replace, data)
    return data

class Config:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = PROJECT_ROOT / config_path
        self._data: Dict[str, Any] = {}
        self._raw_yaml: Dict[str, Any] = {}
        self.reload()

    def reload(self):
        _load_project_env()
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found at: {self.config_path}")
        with open(self.config_path, "r", encoding="utf-8") as f:
            self._raw_yaml = yaml.safe_load(f) or {}
        self._data = _substitute_env_vars(self._raw_yaml)

    def get(self, key_path: str, default: Any = None) -> Any:
        keys = key_path.split(".")
        val = self._data
        for k in keys:
            if isinstance(val, dict) and k in val:
                val = val[k]
            else:
                return default
        return val

    def get_gemini_api_key(self) -> str:
        """Resolve Gemini API key from .env / environment or config.yaml."""
        env_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if env_key:
            return env_key
        for key_path in ("adapters.llm.api_key", "adapters.visual.api_key"):
            val = str(self.get(key_path, "") or "").strip()
            if val and not val.startswith("${"):
                return val
        return ""

    def save_api_key(self, api_key: str) -> None:
        """Persist GEMINI_API_KEY safely to project-local .env file and reload."""
        clean_key = api_key.strip()
        if not ENV_PATH.exists():
            ENV_PATH.write_text("# Dedicated API Keys for Automated System AI\n", encoding="utf-8")
        set_key(str(ENV_PATH), "GEMINI_API_KEY", clean_key)
        os.environ["GEMINI_API_KEY"] = clean_key
        self.reload()

    def save_env_secret(self, env_name: str, value: str) -> None:
        clean_val = (value or "").strip()
        if not clean_val:
            return
        if not ENV_PATH.exists():
            ENV_PATH.write_text("# Dedicated API Keys for Automated System AI\n", encoding="utf-8")
        set_key(str(ENV_PATH), env_name, clean_val)
        os.environ[env_name] = clean_val
        self.reload()

    def update_config_values(self, updates: Dict[str, Any]) -> None:
        """Update nested dot-notation keys in config.yaml and reload."""
        with open(self.config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        for key_path, value in updates.items():
            if value is None:
                continue
            keys = key_path.split(".")
            target = data
            for k in keys[:-1]:
                if k not in target or not isinstance(target[k], dict):
                    target[k] = {}
                target = target[k]
            target[keys[-1]] = value
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
        self.reload()

    @property
    def raw(self) -> Dict[str, Any]:
        return self._data

    def path(self, key: str) -> Path:
        rel = self.get(f"paths.{key}", key)
        return PROJECT_ROOT / rel

# Global singleton
settings = Config()
