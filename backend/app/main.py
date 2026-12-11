"""FastAPI Backend API for BrandForge AI — AI Logo Designing System."""

from __future__ import annotations

import shutil
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from . import database
from .config import ASSETS_DIR, settings
from .image_generator import generate_logo_symbol
from .image_processor import build_brand_kit_zip, compose_lockup_png, save_concept_assets
from .llm_prompt_architect import (
    plan_logo_concepts,
    refine_concept_spec,
    test_llm_connection,
)
from .schemas import (
    BrandBriefRequest,
    ConceptOut,
    ExportLockupRequest,
    ProjectOut,
    ProviderConfigUpdate,
    ProviderTestRequest,
    RefineConceptRequest,
)

database.init_db()

app = FastAPI(
    title="BrandForge AI — Logo Designing System",
    description="Two-stage GenAI logo generation API (LLM Prompt Architect + Diffusion/Vector/Generative Image Models + Pillow Processing).",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


def _to_concept_out(c: dict[str, Any]) -> ConceptOut:
    return ConceptOut(
        id=c["id"],
        project_id=c["project_id"],
        parent_concept_id=c.get("parent_concept_id"),
        version=c["version"],
        title=c["title"],
        direction_type=c["direction_type"],
        rationale=c["rationale"],
        archetype=c["archetype"],
        primary_color=c["primary_color"],
        secondary_color=c["secondary_color"],
        accent_color=c["accent_color"],
        image_prompt=c["image_prompt"],
        negative_prompt=c["negative_prompt"],
        typography_style=c["typography_style"],
        refinement_instruction=c.get("refinement_instruction"),
        icon_url=f"/assets/{c['icon_path']}",
        light_preview_url=f"/assets/{c['light_preview_path']}",
        dark_preview_url=f"/assets/{c['dark_preview_path']}",
        svg_markup=c.get("svg_markup"),
        model_info=c.get("model_info", {}),
        created_at=c["created_at"],
    )


def _to_project_out(p: dict[str, Any]) -> ProjectOut:
    return ProjectOut(
        id=p["id"],
        brand_name=p["brand_name"],
        tagline=p.get("tagline", ""),
        business_type=p["business_type"],
        target_audience=p["target_audience"],
        visual_style=p["visual_style"],
        color_palette=p["color_palette"],
        optional_symbols=p.get("optional_symbols", ""),
        provider_used=p["provider_used"],
        created_at=p["created_at"],
        concepts=[_to_concept_out(c) for c in p.get("concepts", [])],
    )


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "service": "BrandForge AI", "providers": settings.public_summary()}


@app.get("/api/providers")
def get_providers() -> dict:
    return settings.public_summary()


@app.post("/api/providers")
def update_providers(payload: ProviderConfigUpdate) -> dict:
    # Apply key/model updates first so validation checks the new keys
    if payload.hf_token is not None:
        settings.hf_token = payload.hf_token.strip()
    if payload.hf_llm_model:
        settings.hf_llm_model = payload.hf_llm_model.strip()
    if payload.hf_image_model:
        settings.hf_image_model = payload.hf_image_model.strip()
    if payload.gemini_api_key is not None:
        settings.gemini_api_key = payload.gemini_api_key.strip()
    if payload.gemini_llm_model:
        settings.gemini_llm_model = payload.gemini_llm_model.strip()
    if payload.gemini_image_model:
        settings.gemini_image_model = payload.gemini_image_model.strip()
    if payload.openai_api_key is not None:
        settings.openai_api_key = payload.openai_api_key.strip()
    if payload.openai_llm_model:
        settings.openai_llm_model = payload.openai_llm_model.strip()
    if payload.openai_image_model:
        settings.openai_image_model = payload.openai_image_model.strip()

    if payload.default_provider is not None:
        chosen = "local_vector" if payload.default_provider == "local" else payload.default_provider
        if chosen in {"huggingface", "gemini", "openai"} and not settings.is_provider_configured(chosen):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot switch to '{chosen}' without an API key. Please enter a valid API key first.",
            )
        settings.default_provider = chosen

    settings.save_persisted()
    return settings.public_summary()


@app.post("/api/providers/test")
def test_provider(req: ProviderTestRequest) -> dict:
    if not settings.is_provider_configured(req.provider):
        raise HTTPException(
            status_code=400,
            detail=f"Provider '{req.provider}' has no API key configured.",
        )
    try:
        return test_llm_connection(req.provider)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Connection test failed: {str(exc)[:220]}") from exc


@app.get("/api/projects", response_model=list[ProjectOut])
def list_projects() -> list[ProjectOut]:
    return [_to_project_out(p) for p in database.list_projects()]


@app.get("/api/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: str) -> ProjectOut:
    proj = database.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return _to_project_out(proj)


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> dict:
    deleted = database.delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    asset_folder = ASSETS_DIR / project_id
    if asset_folder.exists():
        shutil.rmtree(asset_folder, ignore_errors=True)
    return {"deleted": True, "project_id": project_id}


@app.post("/api/generate", response_model=ProjectOut)
def generate_logos(brief: BrandBriefRequest) -> ProjectOut:
    """Pipeline: Brief -> Language Model Prompt Architect -> Image Model -> Pillow Assets -> SQLite."""
    provider = settings.resolve_provider(brief.provider)
    project_id = uuid.uuid4().hex[:12]

    specs, llm_meta = plan_logo_concepts(brief, provider)

    project_record = {
        "id": project_id,
        "brand_name": brief.brand_name,
        "tagline": brief.tagline,
        "business_type": brief.business_type,
        "target_audience": brief.target_audience,
        "visual_style": brief.visual_style,
        "color_palette": brief.color_palette,
        "optional_symbols": brief.optional_symbols,
        "provider_used": provider,
    }
    database.save_project(project_record)

    for idx, spec in enumerate(specs):
        concept_id = uuid.uuid4().hex[:12]
        seed_text = (
            f"{project_id}:{idx}:{brief.brand_name}:{brief.business_type}:"
            f"{brief.visual_style}:{brief.optional_symbols}:{spec['archetype']}"
        )
        icon_img, svg_markup, img_meta = generate_logo_symbol(
            spec, brief.brand_name, seed_text, provider
        )
        icon_rel, light_rel, dark_rel = save_concept_assets(
            project_id, concept_id, icon_img
        )

        model_info = {
            **llm_meta,
            **img_meta,
            "complexity": spec.get("complexity", "balanced"),
            "shape_style": spec.get("shape_style", "rounded"),
            "visual_style": spec.get("visual_style", brief.visual_style),
            "layout_variant": spec.get("layout_variant", "focal"),
            "render_mode": spec.get("render_mode", "duotone"),
            "frame_shape": spec.get("frame_shape", "none"),
            "has_frame": spec.get("has_frame", False),
            "has_orbit": spec.get("has_orbit", False),
            "has_rays": spec.get("has_rays", False),
            "has_sparkles": spec.get("has_sparkles", False),
            "rotation_deg": spec.get("rotation_deg", 0),
            "stroke_scale": spec.get("stroke_scale", 1.0),
            "icon_scale": spec.get("icon_scale", 1.0),
        }
        database.save_concept(
            {
                "id": concept_id,
                "project_id": project_id,
                "parent_concept_id": None,
                "version": 1,
                "title": spec["title"],
                "direction_type": spec["direction_type"],
                "rationale": spec["rationale"],
                "archetype": spec["archetype"],
                "primary_color": spec["primary_color"],
                "secondary_color": spec["secondary_color"],
                "accent_color": spec["accent_color"],
                "image_prompt": spec["image_prompt"],
                "negative_prompt": spec["negative_prompt"],
                "typography_style": spec["typography_style"],
                "refinement_instruction": None,
                "icon_path": icon_rel,
                "light_preview_path": light_rel,
                "dark_preview_path": dark_rel,
                "svg_markup": svg_markup,
                "model_info": model_info,
            }
        )

    saved = database.get_project(project_id)
    assert saved is not None
    return _to_project_out(saved)


@app.post("/api/concepts/{concept_id}/refine", response_model=ConceptOut)
def refine_concept(concept_id: str, req: RefineConceptRequest) -> ConceptOut:
    """Refine an existing logo concept using natural-language instructions."""
    base = database.get_concept(concept_id)
    if not base:
        raise HTTPException(status_code=404, detail="Concept not found")
    project = database.get_project(base["project_id"])
    if not project:
        raise HTTPException(status_code=404, detail="Parent project not found")

    provider = settings.resolve_provider(req.provider)
    updated_spec, llm_meta = refine_concept_spec(base, req.instruction, provider)

    new_id = uuid.uuid4().hex[:12]
    seed_text = f"{new_id}:{project['brand_name']}:{req.instruction}"
    icon_img, svg_markup, img_meta = generate_logo_symbol(
        updated_spec, project["brand_name"], seed_text, provider
    )
    icon_rel, light_rel, dark_rel = save_concept_assets(
        project["id"], new_id, icon_img
    )

    new_record = {
        "id": new_id,
        "project_id": project["id"],
        "parent_concept_id": base["id"],
        "version": base["version"] + 1,
        "title": updated_spec["title"],
        "direction_type": updated_spec["direction_type"],
        "rationale": updated_spec["rationale"],
        "archetype": updated_spec["archetype"],
        "primary_color": updated_spec["primary_color"],
        "secondary_color": updated_spec["secondary_color"],
        "accent_color": updated_spec["accent_color"],
        "image_prompt": updated_spec["image_prompt"],
        "negative_prompt": updated_spec["negative_prompt"],
        "typography_style": updated_spec["typography_style"],
        "refinement_instruction": req.instruction,
        "icon_path": icon_rel,
        "light_preview_path": light_rel,
        "dark_preview_path": dark_rel,
        "svg_markup": svg_markup,
        "model_info": {
            **llm_meta,
            **img_meta,
            "complexity": updated_spec.get("complexity", "balanced"),
            "shape_style": updated_spec.get("shape_style", "rounded"),
            "visual_style": updated_spec.get("visual_style", project["visual_style"]),
            "layout_variant": updated_spec.get("layout_variant", "focal"),
            "render_mode": updated_spec.get("render_mode", "duotone"),
            "frame_shape": updated_spec.get("frame_shape", "none"),
            "has_frame": updated_spec.get("has_frame", False),
            "has_orbit": updated_spec.get("has_orbit", False),
            "has_rays": updated_spec.get("has_rays", False),
            "has_sparkles": updated_spec.get("has_sparkles", False),
            "rotation_deg": updated_spec.get("rotation_deg", 0),
            "stroke_scale": updated_spec.get("stroke_scale", 1.0),
            "icon_scale": updated_spec.get("icon_scale", 1.0),
        },
    }
    database.save_concept(new_record)
    saved = database.get_concept(new_id)
    assert saved is not None
    return _to_concept_out(saved)


@app.post("/api/concepts/{concept_id}/export")
def export_concept_png(concept_id: str, req: ExportLockupRequest) -> Response:
    """Render and download a high-res PNG lockup with editable brand typography."""
    concept = database.get_concept(concept_id)
    if not concept:
        raise HTTPException(status_code=404, detail="Concept not found")

    png_bytes = compose_lockup_png(
        concept=concept,
        variant=req.variant,
        background=req.background,
        brand_name=req.brand_name,
        tagline=req.tagline,
        font_family=req.font_family,
        font_size=req.font_size,
        letter_spacing=req.letter_spacing,
        text_color=req.text_color,
        size=req.size,
    )
    safe_name = "".join(c if c.isalnum() else "_" for c in req.brand_name).strip("_") or "logo"
    filename = f"{safe_name}_{req.variant}_{req.background}_{req.size}px.png"
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/concepts/{concept_id}/brand-kit")
def export_brand_kit(concept_id: str, brand_name: str | None = None, tagline: str = "") -> Response:
    """Download a ZIP bundle containing icon PNG, light/dark lockups, SVG, and guidelines JSON."""
    concept = database.get_concept(concept_id)
    if not concept:
        raise HTTPException(status_code=404, detail="Concept not found")
    project = database.get_project(concept["project_id"])
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    final_name = (brand_name or project["brand_name"]).strip() or project["brand_name"]
    final_tag = tagline if tagline else project.get("tagline", "")
    zip_bytes = build_brand_kit_zip(project, concept, final_name, final_tag)
    safe_name = "".join(c if c.isalnum() else "_" for c in final_name).strip("_") or "brand"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_brand_kit.zip"'},
    )
