"""Runtime configuration, persistence, and AI provider selection for BrandForge AI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = DATA_DIR / "assets"
DB_PATH = DATA_DIR / "brandforge.db"
SETTINGS_FILE = DATA_DIR / "runtime_settings.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

LOCAL_PROVIDERS = {"local_vector", "local_generative", "local_abstract"}
VALID_PROVIDERS = {"auto", *LOCAL_PROVIDERS, "huggingface", "gemini", "openai"}


@dataclass
class RuntimeConfig:
    """Mutable, persisted runtime settings so model switches persist and actually take effect."""

    default_provider: str = field(
        default_factory=lambda: os.getenv("DEFAULT_PROVIDER", "local_vector").lower()
    )
    hf_token: str = field(default_factory=lambda: os.getenv("HF_TOKEN", "").strip())
    hf_llm_model: str = field(
        default_factory=lambda: os.getenv("HF_LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    )
    hf_image_model: str = field(
        default_factory=lambda: os.getenv(
            "HF_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell"
        )
    )
    gemini_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip()
    )
    gemini_llm_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_LLM_MODEL", "gemini-2.5-flash")
    )
    gemini_image_model: str = field(
        default_factory=lambda: os.getenv(
            "GEMINI_IMAGE_MODEL", "gemini-2.0-flash-exp-image-generation"
        )
    )
    openai_api_key: str = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip()
    )
    openai_llm_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini")
    )
    openai_image_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_IMAGE_MODEL", "dall-e-3")
    )

    def __post_init__(self) -> None:
        self.load_persisted()

    def load_persisted(self) -> None:
        if not SETTINGS_FILE.exists():
            return
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            for key in (
                "default_provider",
                "hf_token",
                "hf_llm_model",
                "hf_image_model",
                "gemini_api_key",
                "gemini_llm_model",
                "gemini_image_model",
                "openai_api_key",
                "openai_llm_model",
                "openai_image_model",
            ):
                val = data.get(key)
                if isinstance(val, str) and (val.strip() or key.endswith(("_token", "_key"))):
                    setattr(self, key, val.strip())
            if self.default_provider == "local":
                self.default_provider = "local_vector"
            if self.default_provider not in VALID_PROVIDERS:
                self.default_provider = "local_vector"
        except Exception:
            pass

    def save_persisted(self) -> None:
        payload = {
            "default_provider": self.default_provider,
            "hf_token": self.hf_token,
            "hf_llm_model": self.hf_llm_model,
            "hf_image_model": self.hf_image_model,
            "gemini_api_key": self.gemini_api_key,
            "gemini_llm_model": self.gemini_llm_model,
            "gemini_image_model": self.gemini_image_model,
            "openai_api_key": self.openai_api_key,
            "openai_llm_model": self.openai_llm_model,
            "openai_image_model": self.openai_image_model,
        }
        SETTINGS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def is_provider_configured(self, provider: str) -> bool:
        if provider in {"local", *LOCAL_PROVIDERS}:
            return True
        if provider == "huggingface":
            return bool(self.hf_token)
        if provider == "gemini":
            return bool(self.gemini_api_key)
        if provider == "openai":
            return bool(self.openai_api_key)
        return False

    def resolve_provider(self, requested: str | None = None) -> str:
        """Select an active AI pipeline provider based on request and available keys."""
        choice = (requested or self.default_provider or "local_vector").lower().strip()
        if choice == "local":
            choice = "local_vector"

        if choice in LOCAL_PROVIDERS:
            return choice

        if choice in {"huggingface", "gemini", "openai"}:
            if self.is_provider_configured(choice):
                return choice
            return "local_vector"

        if self.hf_token:
            return "huggingface"
        if self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        return "local_vector"

    def public_summary(self) -> dict:
        """Return safe provider status without exposing raw API keys."""
        active = self.resolve_provider()
        return {
            "default_provider": self.default_provider,
            "active_provider": active,
            "providers": {
                "local_vector": {
                    "label": "Vector Architect (Zero-Key)",
                    "configured": True,
                    "llm_model": "TF-IDF Cosine Semantic Prompt Architect",
                    "image_model": "4x SSAA Compositional Vector + SVG",
                },
                "local_generative": {
                    "label": "Generative Mesh AI (Zero-Key)",
                    "configured": True,
                    "llm_model": "TF-IDF Cosine Aesthetic Planner",
                    "image_model": "Procedural Layered Glass & Aura Synthesizer",
                },
                "local_abstract": {
                    "label": "Poly Abstract Studio (Zero-Key)",
                    "configured": True,
                    "llm_model": "TF-IDF Cosine Geometric Planner",
                    "image_model": "Kinetic Radial & Isometric Poly Synthesizer",
                },
                "huggingface": {
                    "label": "Hugging Face Cloud",
                    "configured": bool(self.hf_token),
                    "llm_model": self.hf_llm_model,
                    "image_model": self.hf_image_model,
                },
                "gemini": {
                    "label": "Google Gemini & Imagen",
                    "configured": bool(self.gemini_api_key),
                    "llm_model": self.gemini_llm_model,
                    "image_model": self.gemini_image_model,
                },
                "openai": {
                    "label": "OpenAI GPT & DALL-E",
                    "configured": bool(self.openai_api_key),
                    "llm_model": self.openai_llm_model,
                    "image_model": self.openai_image_model,
                },
            },
        }


settings = RuntimeConfig()
