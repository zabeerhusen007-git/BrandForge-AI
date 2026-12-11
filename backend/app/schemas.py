"""Pydantic schemas for requests and responses."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


class BrandBriefRequest(BaseModel):
    brand_name: str = Field(..., min_length=1, max_length=60)
    tagline: str = Field(default="", max_length=100)
    business_type: str = Field(..., min_length=2, max_length=80)
    target_audience: str = Field(default="Modern consumers", max_length=120)
    visual_style: str = Field(default="Minimalist", max_length=60)
    color_palette: list[str] = Field(
        default_factory=lambda: ["#0071E3", "#1D1D1F", "#38BDF8"]
    )
    optional_symbols: str = Field(default="", max_length=120)
    num_concepts: int = Field(default=4, ge=1, le=6)
    provider: str | None = Field(default=None)

    @field_validator("brand_name", "business_type", "visual_style", mode="before")
    @classmethod
    def strip_required(cls, v: str) -> str:
        return (v or "").strip()

    @field_validator("color_palette", mode="before")
    @classmethod
    def normalize_colors(cls, v: list[str] | None) -> list[str]:
        if not v:
            return ["#0071E3", "#1D1D1F", "#38BDF8"]
        cleaned = []
        for c in v[:4]:
            c = str(c).strip()
            if not c.startswith("#"):
                c = "#" + c
            if len(c) in (4, 7):
                cleaned.append(c.upper())
        return cleaned or ["#0071E3", "#1D1D1F", "#38BDF8"]


class RefineConceptRequest(BaseModel):
    instruction: str = Field(..., min_length=2, max_length=300)
    provider: str | None = Field(default=None)

    @field_validator("instruction", mode="before")
    @classmethod
    def strip_instruction(cls, v: str) -> str:
        return (v or "").strip()


class ExportLockupRequest(BaseModel):
    variant: Literal["icon_only", "horizontal", "stacked"] = "horizontal"
    background: Literal["transparent", "light", "dark", "brand"] = "light"
    brand_name: str = Field(..., min_length=1, max_length=60)
    tagline: str = Field(default="", max_length=100)
    font_family: Literal["sans", "display", "serif", "mono", "bold"] = "sans"
    font_size: int = Field(default=72, ge=24, le=160)
    letter_spacing: int = Field(default=2, ge=-4, le=24)
    text_color: str | None = Field(default=None)
    size: Literal[512, 1024, 2048] = 1024


class ProviderConfigUpdate(BaseModel):
    default_provider: Literal[
        "auto",
        "local",
        "local_vector",
        "local_generative",
        "local_abstract",
        "huggingface",
        "gemini",
        "openai",
    ] | None = None
    hf_token: str | None = None
    hf_llm_model: str | None = None
    hf_image_model: str | None = None
    gemini_api_key: str | None = None
    gemini_llm_model: str | None = None
    gemini_image_model: str | None = None
    openai_api_key: str | None = None
    openai_llm_model: str | None = None
    openai_image_model: str | None = None


class ProviderTestRequest(BaseModel):
    provider: Literal[
        "local_vector",
        "local_generative",
        "local_abstract",
        "huggingface",
        "gemini",
        "openai",
    ]


class ConceptOut(BaseModel):
    id: str
    project_id: str
    parent_concept_id: str | None = None
    version: int
    title: str
    direction_type: str
    rationale: str
    archetype: str
    primary_color: str
    secondary_color: str
    accent_color: str
    image_prompt: str
    negative_prompt: str
    typography_style: str
    refinement_instruction: str | None = None
    icon_url: str
    light_preview_url: str
    dark_preview_url: str
    svg_markup: str | None = None
    model_info: dict
    created_at: str


class ProjectOut(BaseModel):
    id: str
    brand_name: str
    tagline: str
    business_type: str
    target_audience: str
    visual_style: str
    color_palette: list[str]
    optional_symbols: str
    provider_used: str
    created_at: str
    concepts: list[ConceptOut] = Field(default_factory=list)
