# MedSeverity AI — Clinical Severity RAG System

**MedSeverity AI** is an enterprise-grade clinical decision support and risk assessment system. It combines deterministic clinical rules engines (**NEWS2**, **qSOFA**, **CURB-65**, **Child-Pugh**, **KDIGO AKI**) with a Retrieval-Augmented Generation (**RAG**) pipeline grounded strictly in authoritative clinical guidelines (**WHO**, **RCP**, **IDSA/BTS**, **AASLD**, **KDIGO**).

---

## 🌟 Key Features & Architecture

```
                               ┌─────────────────────────────┐
                               │     PDF / Clinical Text     │
                               └──────────────┬──────────────┘
                                              │
                                              ▼
                               ┌─────────────────────────────┐
                               │  Clinical Entity Extractor  │
                               │  (Vitals, 35+ Labs, etc.)   │
                               └──────────────┬──────────────┘
                                              │
                       ┌──────────────────────┴──────────────────────┐
                       │                                             │
                       ▼                                             ▼
       ┌───────────────────────────────┐             ┌───────────────────────────────┐
       │   Deterministic Rules Engine  │             │   RAG Guideline Retriever     │
       │ (NEWS2, qSOFA, CURB-65, etc.) │             │  (ChromaDB + Provenance DB)   │
       └───────────────┬───────────────┘             └───────────────┬───────────────┘
                       │                                             │
                       └──────────────────────┬──────────────────────┘
                                              │
                                              ▼
                               ┌─────────────────────────────┐
                               │   Gemini LLM Reasoning      │
                               │   Guardrail & Fallback      │
                               └──────────────┬──────────────┘
                                              │
                       ┌──────────────────────┴──────────────────────┐
                       │                                             │
                       ▼                                             ▼
       ┌───────────────────────────────┐             ┌───────────────────────────────┐
       │   SQLite Audit Trail DB       │             │   React + Vite Frontend UI    │
       │   (assessments_audit.db)      │             │  (Split Assessment Dashboard) │
       └───────────────────────────────┘             └───────────────────────────────┘
```

1. **Deterministic Clinical Rules Engine (`app/rules_engine/`)**:
   - **NEWS2** (National Early Warning Score 2 — 7 vital parameters)
   - **qSOFA** (Quick Sepsis-related Organ Failure Assessment)
   - **CURB-65** (Pneumonia Severity & 30-Day Mortality Risk)
   - **Child-Pugh** (Cirrhosis Hepatic Functional Reserve & Severity)
   - **KDIGO AKI** (Acute Kidney Injury Definition & Staging)

2. **RAG Clinical Knowledge Base (`app/rag/`)**:
   - **Strict Provenance Gate**: Built exclusively from verifiable, real-world guidelines (WHO IRIS, RCP UK, IDSA/BTS, AASLD, KDIGO).
   - **Verification Pipeline**: 4-stage gate enforcing valid source metadata, license compliance, duplicate hash suppression, and date currency (< 5 years).
   - **Dual Storage**: Vector embeddings in **ChromaDB** (`medical_guidelines` collection) + Immutable source metadata store in **SQLite** (`rag_source_documents.db`).
   - **Benchmark Retrieval**: Achieves **100% retrieval hit rate** across clinical benchmark queries (`python -m app.rag.retrieval_eval`).

3. **LLM Reasoning & Guardrails Layer (`app/llm/`)**:
   - Powered by **Google Gemini API** (with automatic OpenRouter fallback).
   - **Clinical Guardrail**: Scores and risk tiers are computed deterministically by the rules engine—the LLM is prohibited from modifying rule outputs and focuses purely on clinical synthesis.
   - **JSON Schema Validation**: Strict Pydantic output validation with single-retry recovery mechanism.

4. **Clinical Entity Extractor (`app/extraction/`)**:
   - Regex-based clinical parser extracting vitals, age, blood pressure formats, and **35+ laboratory parameters** (CMP, CBC, LFTs, Cardiac Markers, Inflammatory Markers, Thyroid, ABG).

5. **Modern React + Vite Frontend (`frontend/`)**:
   - **Split Dashboard Layout**: Left/center section displays the main Severity Score gauge, Level badge, Key Findings, Rule Evaluations, and Evidence Citations.
   - **Right Side Panel**: Dedicated side column displaying Extracted Clinical Text and Retrieved Guideline Chunks with match percentages.
   - **Tailwind CSS + Glassmorphic Design**: Styled dark theme with smooth micro-animations.

6. **Audit Trail Logging (`app/audit/`)**:
   - Every assessment snapshot is logged to SQLite (`assessments_audit.db`) with timestamp, input hash, calculated scores, and retrieved source chunk IDs for auditability.

---

## 📁 Repository Structure

```
clinical-severity-rag/
├── api/
│   └── main.py                     # FastAPI application entrypoint & middleware
├── app/
│   ├── api/
│   │   └── routes_assessment.py    # REST endpoints (/api/assessment, /api/assessment/text)
│   ├── audit/
│   │   └── audit_logger.py         # SQLite audit trail database logger
│   ├── extraction/
│   │   └── extractor.py            # Clinical entity & vital/lab extractor
│   ├── llm/
│   │   ├── gemini_client.py        # Gemini API wrapper with OpenRouter fallback
│   │   ├── prompts.py              # Clinical reasoning prompts & guardrails
│   │   ├── reasoning.py            # RAG reasoning orchestrator & retry validator
│   │   └── schema.py               # Pydantic JSON contract for LLM outputs
│   ├── rag/
│   │   ├── embed.py                # Embedding wrapper (all-MiniLM-L6-v2)
│   │   ├── ingest.py               # Section-aware PDF/text document chunker
│   │   ├── retrieval_eval.py       # 16-query retrieval quality evaluation suite
│   │   ├── retriever.py            # ChromaDB vector retriever
│   │   ├── schema.py               # SourceDocument & GuidelineChunk schemas
│   │   ├── store.py                # SQLite provenance store & ChromaDB vector store
│   │   ├── verify.py               # 4-stage guideline verification gate
│   │   └── versioning.py           # Guideline revision & audit management
│   ├── rules_engine/
│   │   ├── base.py                 # Abstract ClinicalRule interface & RuleResult
│   │   ├── child_pugh.py           # Child-Pugh cirrhosis classification
│   │   ├── curb65.py               # CURB-65 pneumonia risk calculation
│   │   ├── news2.py                # NEWS2 score calculation
│   │   ├── qsofa.py                # qSOFA sepsis risk calculation
│   │   └── registry.py             # Rules registry & execution dispatcher
│   ├── schemas/
│   │   └── clinical_data.py        # Internal data contract & unit normalizers
│   └── pipeline.py                 # Full assessment pipeline orchestrator
├── frontend/                       # React 18 + Vite + Tailwind CSS UI
│   ├── src/
│   │   ├── api/client.ts           # Axios backend API client
│   │   ├── components/
│   │   │   ├── ExtractedText.tsx   # Extracted clinical text panel
│   │   │   ├── Header.tsx          # Sticky navbar header
│   │   │   ├── RetrievedChunks.tsx # Guideline chunks side panel
│   │   │   ├── SeverityDashboard.tsx # Severity assessment gauge & results
│   │   │   └── Sidebar.tsx         # Knowledge Base status sidebar
│   │   └── App.tsx                 # Main layout wrapper
├── knowledge_base/                 # Authoritative medical guidelines corpus
│   ├── WHO_Sepsis_3_Guideline_2023.txt
│   ├── RCP_NEWS2_National_Guideline_2023.txt
│   ├── IDSA_BTS_Pneumonia_CURB65_Guideline_2023.txt
│   ├── AASLD_Cirrhosis_ChildPugh_Guideline_2023.txt
│   └── KDIGO_Acute_Kidney_Injury_Guideline_2023.txt
├── tests/                          # Automated Pytest test suite
├── enhance_knowledge_base.py       # Knowledge base ingestion script
├── requirements.txt                # Python dependencies
└── README.md                       # Project documentation
```

---

## 🚀 Quickstart Guide

### 1. Environment Setup

Clone the repository and set up a Python virtual environment:

```powershell
# Create & activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

Create a `.env` file in the root directory:

```env
GEMINI_API_KEY=your_gemini_api_key_here
OPENROUTER_API_KEY=optional_openrouter_fallback_key
EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2
CHROMADB_PATH=./vectordb
```

---

### 2. Ingest Knowledge Base

Populate ChromaDB and the SQLite provenance store with authoritative clinical guidelines:

```powershell
$env:PYTHONPATH="."
python enhance_knowledge_base.py
```

Evaluate retrieval quality against the 16 clinical benchmark queries:

```powershell
$env:PYTHONPATH="."
python -m app.rag.retrieval_eval
```

---

### 3. Run Backend API Server

Start the FastAPI server:

```powershell
$env:PYTHONPATH="."
python -m uvicorn api.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`. Interactive docs are available at `http://localhost:8000/docs`.

---

### 4. Run Frontend Dashboard

Open a new terminal and launch the Vite development server:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## 🧪 Testing

Run the automated Pytest suite (15 unit tests covering rules engine calculations, unit normalizations, RAG source verification, and pipeline execution):

```powershell
$env:PYTHONPATH="."
pytest tests/
```

---

## 🔌 API Endpoints Reference

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/assessment` | `POST` | Upload PDF report file for full extraction, RAG retrieval & severity assessment |
| `/api/assessment/text` | `POST` | Send raw clinical text string for assessment |
| `/api/kb/status` | `GET` | Get Knowledge Base collection readiness & document count |
| `/api/kb/rebuild` | `POST` | Re-ingest documents from `knowledge_base/` |
| `/api/health` | `GET` | Health check endpoint |

---

## 🛡️ License & Compliance

MedSeverity AI is intended for decision support and educational reference. Rule scoring engines implement validated clinical scoring algorithms published by the Royal College of Physicians (NEWS2), Singer et al. (qSOFA), Lim et al. (CURB-65), AASLD (Child-Pugh), and KDIGO.
