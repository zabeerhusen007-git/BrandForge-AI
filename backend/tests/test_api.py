"""Automated API & pipeline tests for BrandForge AI."""

from __future__ import annotations

import io
import zipfile
from fastapi.testclient import TestClient
from PIL import Image, ImageChops

from app.main import app

client = TestClient(app)


def test_health_and_provider_switching() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"

    # Switching to cloud without key must fail cleanly with 400
    bad = client.post("/api/providers", json={"default_provider": "huggingface"})
    assert bad.status_code == 400

    # Switching among all 3 zero-key local models persists and updates active_provider
    for mode in ("local_generative", "local_abstract", "local_vector"):
        sw = client.post("/api/providers", json={"default_provider": mode})
        assert sw.status_code == 200
        assert sw.json()["active_provider"] == mode


def test_distinct_symbols_styles_and_three_engines() -> None:
    # Semantic TF-IDF brief ("eco delivery bikes" without exact word "leaf")
    r_sem = client.post(
        "/api/generate",
        json={
            "brand_name": "GreenCycle",
            "business_type": "Sustainability and eco delivery",
            "visual_style": "Minimalist",
            "color_palette": ["#10B981", "#064E3B", "#34D399"],
            "num_concepts": 2,
            "provider": "local_vector",
        },
    )
    assert r_sem.status_code == 200
    p_sem = r_sem.json()
    assert p_sem["concepts"][0]["archetype"] == "leaf"

    # Compare all 3 zero-key engines on the same brief -> distinct pixel outputs
    projs = []
    imgs = []
    for engine in ("local_vector", "local_generative", "local_abstract"):
        resp = client.post(
            "/api/generate",
            json={
                "brand_name": "OrbitX",
                "business_type": "Aerospace Tech",
                "visual_style": "Futuristic",
                "color_palette": ["#0071E3", "#1D1D1F", "#38BDF8"],
                "optional_symbols": "rocket",
                "num_concepts": 2,
                "provider": engine,
            },
        )
        assert resp.status_code == 200
        pj = resp.json()
        assert pj["provider_used"] == engine
        projs.append(pj["id"])
        imgs.append(Image.open(io.BytesIO(client.get(pj["concepts"][0]["icon_url"]).content)))

    assert ImageChops.difference(imgs[0], imgs[1]).getbbox() is not None
    assert ImageChops.difference(imgs[0], imgs[2]).getbbox() is not None
    assert ImageChops.difference(imgs[1], imgs[2]).getbbox() is not None

    for pid in [p_sem["id"], *projs]:
        client.delete(f"/api/projects/{pid}")


def test_generate_refine_export_and_cleanup() -> None:
    gen_res = client.post(
        "/api/generate",
        json={
            "brand_name": "KLE Nova",
            "tagline": "Intelligence in Motion",
            "business_type": "AI Software & Cloud",
            "target_audience": "Developers and Startups",
            "visual_style": "Futuristic",
            "color_palette": ["#2563EB", "#0F172A", "#38BDF8"],
            "optional_symbols": "bolt",
            "num_concepts": 3,
            "provider": "local_vector",
        },
    )
    assert gen_res.status_code == 200
    proj = gen_res.json()
    project_id = proj["id"]
    first = proj["concepts"][0]
    assert first["archetype"] == "bolt"

    ref_res = client.post(
        f"/api/concepts/{first['id']}/refine",
        json={
            "instruction": "Make it simpler with emerald green #10B981 and a shield symbol",
            "provider": "local_vector",
        },
    )
    assert ref_res.status_code == 200
    refined = ref_res.json()
    assert refined["version"] == 2
    assert refined["primary_color"] == "#10B981"
    assert refined["archetype"] == "shield"

    # Test real structural adjustments (outline / cutout / tilt) produce distinct pixels
    ref_outline = client.post(
        f"/api/concepts/{refined['id']}/refine",
        json={"instruction": "Make it line art outline inside a hexagon tilted 18 degrees", "provider": "local_vector"},
    )
    assert ref_outline.status_code == 200
    r_out = ref_outline.json()
    assert r_out["model_info"]["render_mode"] == "outline"
    assert r_out["model_info"]["frame_shape"] == "hexagon"
    assert r_out["model_info"]["rotation_deg"] == 18

    img_v2 = Image.open(io.BytesIO(client.get(refined["icon_url"]).content))
    img_v3 = Image.open(io.BytesIO(client.get(r_out["icon_url"]).content))
    assert ImageChops.difference(img_v2, img_v3).getbbox() is not None

    exp_res = client.post(
        f"/api/concepts/{refined['id']}/export",
        json={
            "variant": "horizontal",
            "background": "dark",
            "brand_name": "KLE Nova AI",
            "tagline": "Build Smarter",
            "font_family": "bold",
            "font_size": 76,
            "letter_spacing": 3,
            "size": 1024,
        },
    )
    assert exp_res.status_code == 200
    assert Image.open(io.BytesIO(exp_res.content)).width > 1000

    zip_res = client.get(f"/api/concepts/{refined['id']}/brand-kit")
    assert zip_res.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(zip_res.content))
    assert "01_icon_transparent_1024.png" in zf.namelist()
    assert "brand_guidelines.json" in zf.namelist()

    del_res = client.delete(f"/api/projects/{project_id}")
    assert del_res.status_code == 200
