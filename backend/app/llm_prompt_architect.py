"""Stage A: Language Model — TF-IDF Semantic Brief-to-Prompt Architect & Fine-Grained Refinement Planner."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from typing import Any

import httpx

from .config import LOCAL_PROVIDERS, settings
from .schemas import BrandBriefRequest

ARCHETYPE_CORPUS: dict[str, str] = {
    "rocket": "rocket launch space aerospace shuttle orbit startup boost fast growth velocity",
    "bolt": "bolt flash electric ev charge energy power volt thunder lightning battery speed",
    "globe": "globe world earth planet global international network cloud web shipping travel",
    "cube": "cube block 3d crypto blockchain modular logistics box architecture software",
    "diamond": "diamond gem crystal jewel luxury facet premium clarity value",
    "heart": "heart love care charity dating kindness wellness life family community",
    "sun": "sun solar sunrise bright shine radiant daylight warmth renewable energy",
    "moon": "moon lunar night sleep dream crescent astro calm evening meditation",
    "book": "book education learning school university college academy study reading knowledge",
    "music": "music audio sound beat podcast radio tune melody studio concert",
    "camera": "camera photo photography lens film cinema video media creator studio",
    "house": "house home realty real estate architecture property interior construction",
    "medical": "medical clinic hospital pharmacy healthcare doctor health wellness care",
    "wings": "wings bird eagle falcon phoenix fly flight swift delivery courier freedom",
    "cup": "cup coffee cafe tea espresso roast bakery food kitchen drink brew",
    "leaf": "leaf eco green sustainability organic nature plant farm agriculture bio recycle",
    "lotus": "lotus yoga spa mindfulness meditation floral beauty calm balance",
    "circuit": "circuit ai artificial intelligence tech software saas data cyber code robot chip",
    "shield": "shield fintech bank security trust insurance legal guard vault payment cyber",
    "crown": "crown luxury fashion royal gold watch boutique vip hotel prestige king",
    "flame": "flame fire ignite sport fitness gym heat hot sauce energy passion",
    "mountain": "mountain peak summit hike outdoor travel adventure camp explore climb",
    "compass": "compass navigation guide logistics cargo marine voyage direction travel",
    "wave": "wave water ocean sea aqua surf flow stream drink beverage sound",
    "infinity": "infinity loop connect network sync forever link social endless",
    "prism": "prism design creative art light spectrum crystal agency studio visual",
    "spark": "spark star nova idea magic innovation bright future intelligence",
    "monogram": "monogram letter initial typography wordmark emblem signature brand",
}

ARCHETYPES = list(ARCHETYPE_CORPUS.keys())


def _tokenize_ngrams(text: str) -> Counter[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    counts: Counter[str] = Counter(words)
    for w in words:
        if len(w) >= 3:
            for i in range(len(w) - 2):
                counts[f"ng:{w[i:i+3]}"] += 0.35
    return counts


def _rank_archetypes_tfidf(query: str) -> list[str]:
    """Rank all 28 archetypes using TF-IDF cosine similarity over word + char-trigram embeddings."""
    if not query.strip():
        return []
    q_vec = _tokenize_ngrams(query)
    doc_vecs = {arch: _tokenize_ngrams(desc) for arch, desc in ARCHETYPE_CORPUS.items()}

    n_docs = len(doc_vecs)
    df: Counter[str] = Counter()
    for dv in doc_vecs.values():
        for term in dv:
            df[term] += 1

    def _tfidf(vec: Counter[str]) -> dict[str, float]:
        out: dict[str, float] = {}
        for term, tf in vec.items():
            idf = math.log((1 + n_docs) / (1 + df.get(term, 0))) + 1.0
            out[term] = tf * idf
        return out

    q_w = _tfidf(q_vec)
    q_norm = math.sqrt(sum(v * v for v in q_w.values())) or 1.0

    scored: list[tuple[float, str]] = []
    for arch, dv in doc_vecs.items():
        d_w = _tfidf(dv)
        d_norm = math.sqrt(sum(v * v for v in d_w.values())) or 1.0
        dot = sum(q_w.get(t, 0.0) * val for t, val in d_w.items())
        exact_boost = 1.5 if re.search(rf"\b{re.escape(arch)}\b", query.lower()) else 0.0
        score = (dot / (q_norm * d_norm)) + exact_boost
        if score > 0.02:
            scored.append((score, arch))

    scored.sort(reverse=True)
    return [arch for _, arch in scored]


COLOR_NAME_MAP = {
    "emerald": "#10B981",
    "green": "#16A34A",
    "mint": "#2DD4BF",
    "teal": "#0D9488",
    "cyan": "#06B6D4",
    "sky": "#0EA5E9",
    "blue": "#0071E3",
    "navy": "#1E3A8A",
    "indigo": "#4F46E5",
    "purple": "#7C3AED",
    "violet": "#8B5CF6",
    "pink": "#EC4899",
    "coral": "#F43F5E",
    "rose": "#E11D48",
    "red": "#DC2626",
    "crimson": "#BE123C",
    "orange": "#EA580C",
    "amber": "#D97706",
    "gold": "#CA8A04",
    "yellow": "#EAB308",
    "black": "#111827",
    "charcoal": "#1E293B",
    "slate": "#475569",
    "silver": "#94A3B8",
    "white": "#F8FAFC",
}

VISUAL_STYLE_PROFILES = {
    "minimalist": {
        "complexity": "minimal",
        "shape_style": "sharp",
        "typography_style": "sans",
        "default_frame": "none",
        "prompt_flavor": "ultra-clean minimalist flat vector logo, crisp negative space, pure geometric balance",
    },
    "geometric": {
        "complexity": "balanced",
        "shape_style": "sharp",
        "typography_style": "display",
        "default_frame": "hexagon",
        "prompt_flavor": "precision faceted geometric vector logo, golden-ratio polygons, sharp architectural symmetry",
    },
    "futuristic": {
        "complexity": "balanced",
        "shape_style": "tech",
        "typography_style": "mono",
        "default_frame": "circle",
        "prompt_flavor": "futuristic sci-fi tech emblem, angular chamfered lines, orbital rings, cyber precision",
    },
    "luxury": {
        "complexity": "detailed",
        "shape_style": "emblem",
        "typography_style": "serif",
        "default_frame": "circle",
        "prompt_flavor": "refined luxury brand crest, fine metallic hairline rings, symmetrical high-fashion poise",
    },
    "playful": {
        "complexity": "balanced",
        "shape_style": "rounded",
        "typography_style": "bold",
        "default_frame": "squircle",
        "prompt_flavor": "energetic playful modern brand icon, smooth rounded shapes, vibrant friendly silhouette",
    },
    "vintage emblem": {
        "complexity": "detailed",
        "shape_style": "stamp",
        "typography_style": "serif",
        "default_frame": "circle",
        "prompt_flavor": "classic heritage stamp badge logo, double notched seal ring, timeless craft emblem",
    },
}

# 6 genuinely distinct architectural compositions so generated concepts are never repetitive clones
CONCEPT_COMPOSITIONS = [
    {
        "direction_type": "Signature Focal Mark",
        "title_suffix": "Focal Mark",
        "layout_variant": "focal",
        "render_mode": "duotone",
        "frame_shape": "none",
        "has_orbit": False,
        "has_rays": False,
        "has_sparkles": False,
        "rotation_deg": 0,
    },
    {
        "direction_type": "Negative-Space Cutout",
        "title_suffix": "Cutout Seal",
        "layout_variant": "negative_cutout",
        "render_mode": "cutout",
        "frame_shape": "squircle",
        "has_orbit": False,
        "has_rays": False,
        "has_sparkles": False,
        "rotation_deg": 0,
    },
    {
        "direction_type": "Monogram & Crest Fusion",
        "title_suffix": "Monogram Crest",
        "layout_variant": "monogram_fusion",
        "render_mode": "duotone",
        "frame_shape": "shield",
        "has_orbit": False,
        "has_rays": False,
        "has_sparkles": False,
        "rotation_deg": 0,
    },
    {
        "direction_type": "Dynamic Orbital Emblem",
        "title_suffix": "Orbital Emblem",
        "layout_variant": "orbital_crest",
        "render_mode": "duotone",
        "frame_shape": "circle",
        "has_orbit": True,
        "has_rays": False,
        "has_sparkles": True,
        "rotation_deg": -10,
    },
    {
        "direction_type": "Precision Line-Art Mark",
        "title_suffix": "Line-Art Mark",
        "layout_variant": "line_art",
        "render_mode": "outline",
        "frame_shape": "hexagon",
        "has_orbit": False,
        "has_rays": True,
        "has_sparkles": False,
        "rotation_deg": 0,
    },
    {
        "direction_type": "Diamond Facet Stamp",
        "title_suffix": "Facet Stamp",
        "layout_variant": "diamond_stamp",
        "render_mode": "cutout",
        "frame_shape": "diamond",
        "has_orbit": False,
        "has_rays": True,
        "has_sparkles": True,
        "rotation_deg": 0,
    },
]


def _pick_archetypes_for_concepts(brief: BrandBriefRequest) -> list[str]:
    """Ensure requested symbols stay primary across concepts while exploring smart variations."""
    explicit = _rank_archetypes_tfidf(brief.optional_symbols)
    industry = _rank_archetypes_tfidf(f"{brief.business_type} {brief.brand_name} {brief.target_audience}")
    style_low = brief.visual_style.lower()

    if explicit:
        # Honor the user's explicit symbol(s) across the first concepts instead of drifting away,
        # and only introduce complementary domain symbols in later concepts if they asked for 5-6.
        primary = explicit[0]
        secondary = explicit[1] if len(explicit) > 1 else (industry[0] if industry and industry[0] != primary else primary)
        result = [primary, primary, primary, secondary]
        for cand in industry + ARCHETYPES:
            if len(result) >= brief.num_concepts:
                break
            if cand not in result:
                result.append(cand)
        return result[: brief.num_concepts]

    # When no explicit symbol is given, use top industry matches + style-aligned secondary marks
    style_pool: list[str] = []
    if "luxury" in style_low or "vintage" in style_low:
        style_pool = ["crown", "diamond", "shield", "compass", "monogram"]
    elif "futur" in style_low:
        style_pool = ["circuit", "rocket", "bolt", "prism", "cube"]
    elif "playful" in style_low:
        style_pool = ["spark", "sun", "heart", "wave", "rocket"]
    elif "geom" in style_low:
        style_pool = ["prism", "cube", "diamond", "infinity", "circuit"]
    else:
        style_pool = ["spark", "prism", "monogram", "wave", "wings"]

    ordered: list[str] = []
    for candidate in industry + style_pool + ARCHETYPES:
        if candidate in ARCHETYPES and candidate not in ordered:
            ordered.append(candidate)

    if len(industry) <= 1:
        seed = int(hashlib.md5(f"{brief.brand_name}:{brief.business_type}".encode()).hexdigest()[:6], 16)
        head = ordered[0]
        rest = ordered[1:]
        shift = seed % max(1, min(4, len(rest)))
        rest = rest[shift:] + rest[:shift]
        ordered = [head] + rest

    return ordered[: brief.num_concepts]


def _style_profile(visual_style: str) -> dict[str, str]:
    key = visual_style.lower().strip()
    if key in VISUAL_STYLE_PROFILES:
        return VISUAL_STYLE_PROFILES[key]
    for name, prof in VISUAL_STYLE_PROFILES.items():
        if name in key or key in name:
            return prof
    return VISUAL_STYLE_PROFILES["minimalist"]


def _build_local_concepts(brief: BrandBriefRequest, provider: str) -> tuple[list[dict[str, Any]], dict]:
    archetypes = _pick_archetypes_for_concepts(brief)
    profile = _style_profile(brief.visual_style)
    p_colors = brief.color_palette
    primary = p_colors[0]
    secondary = p_colors[1] if len(p_colors) > 1 else "#1D1D1F"
    accent = p_colors[2] if len(p_colors) > 2 else "#38BDF8"
    style_low = brief.visual_style.lower()

    concepts: list[dict[str, Any]] = []
    for idx in range(brief.num_concepts):
        comp = CONCEPT_COMPOSITIONS[idx % len(CONCEPT_COMPOSITIONS)]
        archetype = archetypes[idx]

        # Color role variation
        if idx == 0:
            c1, c2, c3 = primary, secondary, accent
        elif idx == 1:
            c1, c2, c3 = secondary, primary, accent
        elif idx == 2:
            c1, c2, c3 = primary, accent, secondary
        else:
            c1, c2, c3 = accent, secondary, primary

        # Adapt composition cleanly to the requested visual_style
        frame_shape = comp["frame_shape"]
        has_orbit = comp["has_orbit"] or ("futur" in style_low and idx in (0, 3))
        has_rays = comp["has_rays"] or ("vintage" in style_low and idx == 1)
        has_sparkles = comp["has_sparkles"] or ("playful" in style_low and idx in (0, 2))
        render_mode = comp["render_mode"]

        if "minimal" in style_low and idx == 0:
            frame_shape = "none"
            has_orbit = False
            has_rays = False
        elif "geom" in style_low and frame_shape in ("none", "circle") and idx > 0:
            frame_shape = "hexagon" if idx % 2 == 1 else "diamond"
        elif "vintage" in style_low and idx == 0:
            frame_shape = "circle"
            has_rays = True

        symbol_phrase = (
            f"featuring '{brief.optional_symbols}' ({archetype} motif)"
            if brief.optional_symbols.strip()
            else f"centered around a {archetype} symbol"
        )
        engine_hint = (
            "luminous layered glassmorphic mesh gradients, soft aura glow"
            if provider == "local_generative"
            else "kinetic isometric shards and radial geometric facets"
            if provider == "local_abstract"
            else f"crisp scalable vector geometry ({render_mode}, frame={frame_shape})"
        )

        image_prompt = (
            f"Standalone professional logo icon (NO messy random text) for '{brief.brand_name}', "
            f"a {brief.business_type} brand for {brief.target_audience}. "
            f"Style: {brief.visual_style} ({profile['prompt_flavor']}), composition: {comp['direction_type']}, "
            f"{symbol_phrase}, {engine_hint}. "
            f"Palette: primary {c1}, secondary {c2}, accent {c3}. Pure white studio backdrop."
        )
        negative_prompt = (
            "photorealistic, cluttered scenery, watermark, blurry, distorted anatomy, gibberish letters"
        )
        rationale = (
            f"{brief.visual_style} {comp['direction_type']} ({render_mode}) featuring the {archetype} motif "
            f"in {c1}/{c3}, tailored for {brief.business_type}."
        )

        concepts.append(
            {
                "title": f"{brief.brand_name} — {comp['title_suffix']}",
                "direction_type": comp["direction_type"],
                "rationale": rationale,
                "archetype": archetype,
                "primary_color": c1,
                "secondary_color": c2,
                "accent_color": c3,
                "image_prompt": image_prompt,
                "negative_prompt": negative_prompt,
                "typography_style": profile["typography_style"],
                "complexity": profile["complexity"],
                "shape_style": profile["shape_style"],
                "visual_style": brief.visual_style,
                "layout_variant": comp["layout_variant"],
                "render_mode": render_mode,
                "frame_shape": frame_shape,
                "has_frame": frame_shape != "none",
                "has_orbit": has_orbit,
                "has_rays": has_rays,
                "has_sparkles": has_sparkles,
                "rotation_deg": comp["rotation_deg"],
                "stroke_scale": 1.0,
                "icon_scale": 1.0,
            }
        )

    llm_name = (
        "TF-IDF Cosine Aesthetic Planner"
        if provider == "local_generative"
        else "TF-IDF Cosine Geometric Planner"
        if provider == "local_abstract"
        else "TF-IDF Cosine Semantic Prompt Architect"
    )
    return concepts, {"llm_provider": provider, "llm_model": llm_name}


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    data = json.loads(text)
    if isinstance(data, dict) and "concepts" in data:
        data = data["concepts"]
    if not isinstance(data, list):
        raise ValueError("LLM did not return a JSON array of concepts")
    return data


def _extract_json_obj(text: str) -> dict[str, Any]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("LLM did not return a JSON object")
    return data


def _sanitize_concept_spec(raw: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    archetype = str(raw.get("archetype", fallback["archetype"])).lower().strip()
    if archetype not in ARCHETYPES:
        archetype = fallback["archetype"]

    def _valid_hex(val: Any, default: str) -> str:
        s = str(val or "").strip()
        if re.fullmatch(r"#[0-9A-Fa-f]{6}", s):
            return s.upper()
        return default

    typo = str(raw.get("typography_style", fallback["typography_style"])).lower()
    if typo not in {"sans", "display", "serif", "mono", "bold"}:
        typo = fallback["typography_style"]

    complexity = str(raw.get("complexity", fallback["complexity"])).lower()
    if complexity not in {"minimal", "balanced", "detailed"}:
        complexity = fallback["complexity"]

    shape_style = str(raw.get("shape_style", fallback["shape_style"])).lower()
    if shape_style not in {"sharp", "rounded", "tech", "emblem", "stamp"}:
        shape_style = fallback["shape_style"]

    render_mode = str(raw.get("render_mode", fallback["render_mode"])).lower()
    if render_mode not in {"solid", "duotone", "outline", "cutout"}:
        render_mode = fallback["render_mode"]

    frame_shape = str(raw.get("frame_shape", fallback["frame_shape"])).lower()
    if frame_shape not in {"none", "circle", "squircle", "hexagon", "diamond", "shield"}:
        frame_shape = fallback["frame_shape"]

    return {
        "title": str(raw.get("title") or fallback["title"])[:80],
        "direction_type": str(raw.get("direction_type") or fallback["direction_type"])[:50],
        "rationale": str(raw.get("rationale") or fallback["rationale"])[:300],
        "archetype": archetype,
        "primary_color": _valid_hex(raw.get("primary_color"), fallback["primary_color"]),
        "secondary_color": _valid_hex(raw.get("secondary_color"), fallback["secondary_color"]),
        "accent_color": _valid_hex(raw.get("accent_color"), fallback["accent_color"]),
        "image_prompt": str(raw.get("image_prompt") or fallback["image_prompt"])[:700],
        "negative_prompt": str(raw.get("negative_prompt") or fallback["negative_prompt"])[:350],
        "typography_style": typo,
        "complexity": complexity,
        "shape_style": shape_style,
        "visual_style": str(raw.get("visual_style") or fallback["visual_style"]),
        "layout_variant": str(raw.get("layout_variant") or fallback["layout_variant"]),
        "render_mode": render_mode,
        "frame_shape": frame_shape,
        "has_frame": frame_shape != "none",
        "has_orbit": bool(raw.get("has_orbit", fallback["has_orbit"])),
        "has_rays": bool(raw.get("has_rays", fallback["has_rays"])),
        "has_sparkles": bool(raw.get("has_sparkles", fallback["has_sparkles"])),
        "rotation_deg": int(raw.get("rotation_deg", fallback.get("rotation_deg", 0))),
        "stroke_scale": float(raw.get("stroke_scale", fallback.get("stroke_scale", 1.0))),
        "icon_scale": float(raw.get("icon_scale", fallback.get("icon_scale", 1.0))),
    }


def _call_openai_compatible_llm(
    url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 1400,
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]


def _call_gemini_llm(api_key: str, model: str, system_prompt: str, user_prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1400},
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]


def test_llm_connection(provider: str) -> dict:
    """Live connectivity test for the chosen Language Model."""
    if provider in LOCAL_PROVIDERS:
        return {"ok": True, "detail": f"{provider} TF-IDF semantic engine ready locally (0 ms)."}
    sys_p = "Reply with strictly the word: OK"
    usr_p = "Ping"
    if provider == "huggingface":
        txt = _call_openai_compatible_llm(
            "https://router.huggingface.co/v1/chat/completions",
            settings.hf_token,
            settings.hf_llm_model,
            sys_p,
            usr_p,
        )
        return {"ok": True, "detail": f"Connected to {settings.hf_llm_model} ({txt.strip()[:20]})"}
    if provider == "gemini":
        txt = _call_gemini_llm(settings.gemini_api_key, settings.gemini_llm_model, sys_p, usr_p)
        return {"ok": True, "detail": f"Connected to {settings.gemini_llm_model} ({txt.strip()[:20]})"}
    if provider == "openai":
        txt = _call_openai_compatible_llm(
            "https://api.openai.com/v1/chat/completions",
            settings.openai_api_key,
            settings.openai_llm_model,
            sys_p,
            usr_p,
        )
        return {"ok": True, "detail": f"Connected to {settings.openai_llm_model} ({txt.strip()[:20]})"}
    raise ValueError(f"Unsupported provider: {provider}")


def plan_logo_concepts(
    brief: BrandBriefRequest, provider: str
) -> tuple[list[dict[str, Any]], dict]:
    """Generate structured logo concept specs & diffusion prompts from a brand brief."""
    fallback_concepts, fallback_meta = _build_local_concepts(brief, provider)
    if provider in {"local", *LOCAL_PROVIDERS}:
        return fallback_concepts, fallback_meta

    system_prompt = (
        "You are an expert Brand Identity & GenAI Prompt Architect. "
        "Given a brand brief, output ONLY a valid JSON array of logo concept objects. "
        "Each object must contain keys: title, direction_type, rationale, archetype "
        f"(choose strictly one from {ARCHETYPES}), primary_color (#RRGGBB), "
        "secondary_color (#RRGGBB), accent_color (#RRGGBB), image_prompt "
        "(a clean diffusion prompt for a centered vector logo symbol on pure white background with NO text), "
        "negative_prompt, typography_style (one of: sans, display, serif, mono, bold), "
        "complexity (minimal, balanced, detailed), shape_style (sharp, rounded, tech, emblem, stamp), "
        "render_mode (duotone, cutout, outline, solid), frame_shape (none, circle, squircle, hexagon, diamond, shield)."
    )
    user_prompt = (
        f"Create {brief.num_concepts} distinct logo concepts for:\n"
        f"- Brand Name: {brief.brand_name}\n"
        f"- Tagline: {brief.tagline or 'None'}\n"
        f"- Business Type: {brief.business_type}\n"
        f"- Target Audience: {brief.target_audience}\n"
        f"- Visual Style: {brief.visual_style}\n"
        f"- Preferred Colors: {', '.join(brief.color_palette)}\n"
        f"- Optional Symbols: {brief.optional_symbols or 'AI choice'}\n"
        "Return ONLY the JSON array."
    )

    try:
        if provider == "huggingface":
            raw_text = _call_openai_compatible_llm(
                "https://router.huggingface.co/v1/chat/completions",
                settings.hf_token,
                settings.hf_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.hf_llm_model
        elif provider == "openai":
            raw_text = _call_openai_compatible_llm(
                "https://api.openai.com/v1/chat/completions",
                settings.openai_api_key,
                settings.openai_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.openai_llm_model
        elif provider == "gemini":
            raw_text = _call_gemini_llm(
                settings.gemini_api_key,
                settings.gemini_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.gemini_llm_model
        else:
            return fallback_concepts, fallback_meta

        parsed = _extract_json_array(raw_text)
        sanitized = []
        for idx, fb in enumerate(fallback_concepts):
            item = parsed[idx] if idx < len(parsed) and isinstance(parsed[idx], dict) else {}
            sanitized.append(_sanitize_concept_spec(item, fb))

        return sanitized, {"llm_provider": provider, "llm_model": model_used}
    except Exception as exc:
        fallback_meta["llm_fallback_reason"] = f"{provider} LLM error: {str(exc)[:180]}"
        return fallback_concepts, fallback_meta


def _refine_locally(
    base: dict[str, Any], instruction: str, provider: str
) -> tuple[dict[str, Any], dict]:
    low = instruction.lower()
    m_info = base.get("model_info", {})
    updated = {
        "title": base["title"],
        "direction_type": base["direction_type"],
        "rationale": base["rationale"],
        "archetype": base["archetype"],
        "primary_color": base["primary_color"],
        "secondary_color": base["secondary_color"],
        "accent_color": base["accent_color"],
        "image_prompt": base["image_prompt"],
        "negative_prompt": base["negative_prompt"],
        "typography_style": base["typography_style"],
        "complexity": m_info.get("complexity", "balanced"),
        "shape_style": m_info.get("shape_style", "rounded"),
        "visual_style": m_info.get("visual_style", "Minimalist"),
        "layout_variant": m_info.get("layout_variant", "focal"),
        "render_mode": m_info.get("render_mode", "duotone"),
        "frame_shape": m_info.get("frame_shape", "none"),
        "has_frame": m_info.get("has_frame", False),
        "has_orbit": m_info.get("has_orbit", False),
        "has_rays": m_info.get("has_rays", False),
        "has_sparkles": m_info.get("has_sparkles", False),
        "rotation_deg": int(m_info.get("rotation_deg", 0)),
        "stroke_scale": float(m_info.get("stroke_scale", 1.0)),
        "icon_scale": float(m_info.get("icon_scale", 1.0)),
    }

    # 1. Colors
    hexes = re.findall(r"#[0-9A-Fa-f]{6}", instruction)
    if hexes:
        updated["primary_color"] = hexes[0].upper()
        if len(hexes) > 1:
            updated["accent_color"] = hexes[1].upper()

    matched_colors = [
        hex_val for name, hex_val in COLOR_NAME_MAP.items() if re.search(rf"\b{name}\b", low)
    ]
    if matched_colors and not hexes:
        updated["primary_color"] = matched_colors[0]
        if len(matched_colors) > 1:
            updated["accent_color"] = matched_colors[1]

    if "invert" in low or "swap color" in low:
        updated["primary_color"], updated["secondary_color"] = (
            updated["secondary_color"],
            updated["primary_color"],
        )

    # 2. Symbol swap
    matched_archs = _rank_archetypes_tfidf(instruction)
    if matched_archs:
        top_arch = matched_archs[0]
        if any(tok in ARCHETYPE_CORPUS[top_arch] for tok in re.findall(r"[a-z]+", low)):
            updated["archetype"] = top_arch

    # 3. Render mode adjustments (outline / cutout / solid)
    if any(w in low for w in ("outline", "line art", "line-art", "wireframe", "stroke only")):
        updated["render_mode"] = "outline"
    elif any(w in low for w in ("cutout", "negative space", "punch", "stencil")):
        updated["render_mode"] = "cutout"
        if updated["frame_shape"] == "none":
            updated["frame_shape"] = "squircle"
    elif any(w in low for w in ("solid", "filled", "duotone", "gradient")):
        updated["render_mode"] = "duotone"

    # 4. Frame shapes
    for shape in ("hexagon", "diamond", "squircle", "shield", "circle"):
        if shape in low:
            updated["frame_shape"] = shape
            break
    if any(w in low for w in ("remove frame", "no frame", "remove border", "no border", "frameless")):
        updated["frame_shape"] = "none"

    # 5. Rotation / tilt / scale / stroke weight
    deg_match = re.search(r"(-?\d{1,2})\s*(?:deg|degree|degrees)", low)
    if deg_match:
        updated["rotation_deg"] = max(-45, min(45, int(deg_match.group(1))))
    elif any(w in low for w in ("tilt", "angle", "slant", "rotate")):
        updated["rotation_deg"] = 18 if updated["rotation_deg"] == 0 else -updated["rotation_deg"]
    elif any(w in low for w in ("upright", "straight", "level")):
        updated["rotation_deg"] = 0

    if any(w in low for w in ("thick", "bold line", "heavy")):
        updated["stroke_scale"] = 1.45
    elif any(w in low for w in ("thin", "delicate", "fine line", "lightweight")):
        updated["stroke_scale"] = 0.68

    if any(w in low for w in ("bigger", "larger", "zoom in")):
        updated["icon_scale"] = 1.15
    elif any(w in low for w in ("smaller", "compact", "more padding")):
        updated["icon_scale"] = 0.78

    # 6. Style & decorative layers
    if any(w in low for w in ("simpl", "minimal", "clean", "less detail", "flat")):
        updated["complexity"] = "minimal"
        updated["shape_style"] = "sharp"
        updated["visual_style"] = "Minimalist"
        updated["frame_shape"] = "none"
        updated["has_orbit"] = False
        updated["has_rays"] = False
        updated["has_sparkles"] = False
    elif any(w in low for w in ("vintage", "retro", "stamp", "heritage")):
        updated["visual_style"] = "Vintage Emblem"
        updated["shape_style"] = "stamp"
        updated["complexity"] = "detailed"
        updated["frame_shape"] = "circle"
        updated["has_rays"] = True
    elif any(w in low for w in ("luxury", "elegant", "royal", "gold", "serif")):
        updated["visual_style"] = "Luxury"
        updated["shape_style"] = "emblem"
        updated["typography_style"] = "serif"
        if updated["frame_shape"] == "none":
            updated["frame_shape"] = "circle"
    elif any(w in low for w in ("futur", "cyber", "tech", "neon", "sci-fi")):
        updated["visual_style"] = "Futuristic"
        updated["shape_style"] = "tech"
        updated["typography_style"] = "mono"
        updated["has_orbit"] = True
    elif any(w in low for w in ("playful", "fun", "bubbly", "round", "friendly", "soft")):
        updated["visual_style"] = "Playful"
        updated["shape_style"] = "rounded"
        updated["typography_style"] = "bold"
        updated["has_sparkles"] = True
    elif any(w in low for w in ("geometr", "facet", "angular", "sharp", "polygon")):
        updated["visual_style"] = "Geometric"
        updated["shape_style"] = "sharp"
        updated["typography_style"] = "display"
        if updated["frame_shape"] == "none":
            updated["frame_shape"] = "hexagon"

    if any(w in low for w in ("add ring", "add orbit", "orbit", "halo")):
        updated["has_orbit"] = True
    if any(w in low for w in ("no orbit", "remove orbit", "no ring")):
        updated["has_orbit"] = False
    if any(w in low for w in ("sunburst", "rays", "burst")):
        updated["has_rays"] = True
    if any(w in low for w in ("sparkle", "sparkles", "stars")):
        updated["has_sparkles"] = True
    if any(w in low for w in ("monogram", "initial", "crest")):
        updated["layout_variant"] = "monogram_fusion"

    updated["has_frame"] = updated["frame_shape"] != "none"
    updated["image_prompt"] = (
        f"{base['image_prompt']} Refined per request: '{instruction}'. "
        f"Mode={updated['render_mode']}, frame={updated['frame_shape']}, "
        f"archetype={updated['archetype']}, rot={updated['rotation_deg']}deg, "
        f"palette=({updated['primary_color']}, {updated['secondary_color']}, {updated['accent_color']})."
    )
    updated["rationale"] = f"Refined v{base['version'] + 1} ({instruction})."

    return updated, {
        "llm_provider": provider,
        "llm_model": "TF-IDF Cosine Refinement Planner",
    }


def refine_concept_spec(
    base_concept: dict[str, Any], instruction: str, provider: str
) -> tuple[dict[str, Any], dict]:
    """Translate a natural-language refinement into updated design specs."""
    fallback_spec, fallback_meta = _refine_locally(base_concept, instruction, provider)
    if provider in {"local", *LOCAL_PROVIDERS}:
        return fallback_spec, fallback_meta

    system_prompt = (
        "You are an expert Logo Design Prompt Editor. Modify the existing logo concept JSON "
        "according to the user's natural-language refinement instruction. Output ONLY a single valid JSON object "
        "with keys: title, direction_type, rationale, archetype "
        f"(one of {ARCHETYPES}), primary_color (#RRGGBB), secondary_color (#RRGGBB), "
        "accent_color (#RRGGBB), image_prompt, negative_prompt, typography_style "
        "(sans, display, serif, mono, bold), complexity (minimal, balanced, detailed), "
        "shape_style (sharp, rounded, tech, emblem, stamp), visual_style, layout_variant, "
        "render_mode (duotone, cutout, outline, solid), frame_shape (none, circle, squircle, hexagon, diamond, shield), "
        "has_orbit, has_rays, has_sparkles, rotation_deg, stroke_scale, icon_scale."
    )
    user_prompt = (
        f"Current Concept Spec:\n{json.dumps(fallback_spec, indent=2)}\n\n"
        f"Refinement Request: \"{instruction}\"\n"
        "Return ONLY the updated JSON object."
    )

    try:
        if provider == "huggingface":
            raw_text = _call_openai_compatible_llm(
                "https://router.huggingface.co/v1/chat/completions",
                settings.hf_token,
                settings.hf_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.hf_llm_model
        elif provider == "openai":
            raw_text = _call_openai_compatible_llm(
                "https://api.openai.com/v1/chat/completions",
                settings.openai_api_key,
                settings.openai_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.openai_llm_model
        elif provider == "gemini":
            raw_text = _call_gemini_llm(
                settings.gemini_api_key,
                settings.gemini_llm_model,
                system_prompt,
                user_prompt,
            )
            model_used = settings.gemini_llm_model
        else:
            return fallback_spec, fallback_meta

        parsed = _extract_json_obj(raw_text)
        sanitized = _sanitize_concept_spec(parsed, fallback_spec)
        return sanitized, {"llm_provider": provider, "llm_model": model_used}
    except Exception as exc:
        fallback_meta["llm_fallback_reason"] = f"{provider} LLM error: {str(exc)[:180]}"
        return fallback_spec, fallback_meta
