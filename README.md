# BrandForge AI — AI Logo Designing System

**KLE Technological University, Hubballi**  
*Team: Parvez Reshmi, Md Saqeeb Maniyar, Zabeerhusen A H, Sahana I K | Mentor: Supreeta*

---

## 1. Selected AI Models & Two-Stage Pipeline

Because this project runs on standard student hardware (CPU / 8 GB RAM) while also supporting state-of-the-art Diffusion & LLM architectures, **BrandForge AI** implements a **configurable 2-Stage GenAI Pipeline** with automatic offline fallback:

| Pipeline Stage | Cloud Option 1 (Hugging Face Free Tier) | Cloud Option 2 (Google Gemini) | Cloud Option 3 (OpenAI) | Built-in Offline Mode (Zero-Key) |
|---|---|---|---|---|
| **Stage A: Language Model** (Brief → Prompt & Refinement) | `Qwen/Qwen2.5-7B-Instruct` | `gemini-2.5-flash` | `gpt-4o-mini` | Rule-Augmented NLP Prompt Architect |
| **Stage B: Image Model** (Prompt → Logo Symbol) | `black-forest-labs/FLUX.1-schnell` (or `SDXL`) | `imagen-3.0-generate-002` | `dall-e-3` | Parametric Vector-to-Raster Synthesizer (4x SSAA + SVG) |
| **Stage 4: Processing & Storage** | Pillow (`RGBA` alpha extraction, light/dark lockups, PNG/ZIP) + SQLite | Same | Same | Same |

> **Why separate Symbol Generation + Editable Typography?**  
> Diffusion models often struggle with spelling brand names reliably. Following Section 5 of the synopsis, the AI generates the **brand symbol cleanly**, while the application renders the **brand name and tagline as editable typography** and composites high-resolution lockups using **Pillow**.

---

## 2. Project Structure

```text
c:\GenAI\
├── backend\
│   ├── app\
│   │   ├── config.py                # Provider & model settings
│   │   ├── database.py              # SQLite schema & CRUD (projects, concepts)
│   │   ├── schemas.py               # Pydantic request/response validation
│   │   ├── llm_prompt_architect.py  # Stage A: Language Model prompt & refinement engine
│   │   ├── image_generator.py       # Stage B: Diffusion APIs + 4x SSAA Vector Synthesizer
│   │   ├── image_processor.py       # Stage 4: Pillow alpha extraction, lockups & ZIP export
│   │   └── main.py                  # FastAPI REST API + /assets static hosting
│   ├── tests\
│   │   └── test_api.py              # Pytest end-to-end API & image tests
│   ├── .env.example
│   └── requirements.txt
├── frontend\
│   ├── src\
│   │   ├── components\
│   │   │   ├── BriefStep.jsx           # Step 1: Brand brief builder & presets
│   │   │   ├── ConceptGallery.jsx      # Step 2: Side-by-side concept comparison
│   │   │   ├── StudioInspector.jsx     # Step 3: Live preview, typography, refinement, export
│   │   │   ├── ModelSettingsModal.jsx  # Switch LLM & Image models / add API keys
│   │   │   └── HistoryDrawer.jsx       # Load/delete saved SQLite projects
│   │   ├── api.js
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
├── start.ps1
└── README.md
```

---

## 3. Running the Application

### Quick Start (Windows)
Double-click `c:\GenAI\start.bat`, or run in a single terminal:
```powershell
cd c:\GenAI\frontend
npm run dev
```
*(Vite automatically starts the FastAPI backend on port `8001` if it isn't already running.)*
- **Frontend UI:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8001/docs`

### Manual Start
**Terminal 1 (Backend):**
```powershell
cd c:\GenAI\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
```

**Terminal 2 (Frontend):**
```powershell
cd c:\GenAI\frontend
npm run dev
```

### Enabling Cloud Diffusion (`FLUX.1-schnell` / `Imagen 3` / `DALL-E 3`)
1. Copy `backend\.env.example` to `backend\.env` and add `HF_TOKEN`, `GEMINI_API_KEY`, or `OPENAI_API_KEY` — **or**
2. Click the **Model Pill** in the top-right corner of the web UI to select your provider and paste a token for the current session.

---

## 4. Running Automated Tests
```powershell
cd c:\GenAI\backend
.\.venv\Scripts\python.exe -m pytest -v
```
