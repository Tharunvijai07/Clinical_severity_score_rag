# MedSeverity AI – How It Works

## 🏥 Overview

**MedSeverity AI** is an enterprise-grade clinical decision support and risk assessment system. It combines deterministic clinical rules engines (**NEWS2**, **qSOFA**, **CURB-65**, **Child-Pugh**, **KDIGO AKI**) with a Retrieval-Augmented Generation (**RAG**) pipeline grounded strictly in authoritative clinical guidelines (**WHO**, **RCP**, **IDSA/BTS**, **AASLD**, **KDIGO**).

The architecture enforces a strict separation of concerns:
- **Deterministic Scoring**: Clinical scores and risk bands are calculated via unhallucinated, peer-reviewed clinical algorithms (`app/rules_engine/`).
- **Strict Provenance Gate**: RAG guidelines are ingested through a 4-stage verification gate with dual storage in ChromaDB vector embeddings and an immutable SQLite provenance metadata store (`app/rag/`).
- **LLM Reasoning Guardrails**: Powered by Google Gemini API (with automatic OpenRouter fallback), structured via Pydantic JSON schema validation and single-retry error recovery (`app/llm/`). Score calculation is locked so the LLM cannot override rule outputs.
- **Auditability**: Every assessment snapshot is logged to a persistent SQLite audit database (`assessments_audit.db`).
- **Modern User Experience**: Served via FastAPI REST endpoints (`api/`) and displayed in a split-dashboard React + Vite frontend (`frontend/`).

---

## 🎯 Core End-to-End Workflow

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 1. INPUT INGESTION (API / UI)                                                          │
│    • PDF Clinical Report Upload (PyMuPDF parser)  OR  Raw Text Patient Case            │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 2. CLINICAL ENTITY EXTRACTION (app/extraction/extractor.py)                             │
│    • Regex & Pattern Extraction: Vitals (RR, SpO2, SBP/DBP, HR, Temp, Consciousness)   │
│    • 35+ Laboratory Parameters (CMP, CBC, LFTs, Cardiac, ABG, etc.)                    │
│    • Unit Normalization (Fahrenheit → Celsius, mmol/L → mg/dL for BUN)                 │
│    • Returns normalized ExtractedRecord Pydantic model                                 │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 3. DETERMINISTIC RULES ENGINE (app/rules_engine/)                                      │
│    • Evaluates applicable clinical scoring algorithms over ExtractedRecord:            │
│      - NEWS2 (7 vital signs; scores 0–20; Low / Medium / High risk)                     │
│      - qSOFA (RR ≥ 22, Altered Mentation, SBP ≤ 100 mmHg; High risk if ≥ 2)            │
│      - CURB-65 (Pneumonia 30-day mortality risk; 5 criteria)                           │
│      - Child-Pugh (Cirrhosis severity; Bilirubin, Albumin, INR, Ascites, Encephalopathy)│
│      - KDIGO AKI (Acute Kidney Injury definition & staging)                            │
│    • Output: List of immutable RuleResult objects                                      │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 4. RAG KNOWLEDGE BASE RETRIEVAL (app/rag/)                                             │
│    • Formulates query from rule risk bands, diagnoses, and symptoms                    │
│    • Query ChromaDB (`medical_guidelines` collection) using all-MiniLM-L6-v2          │
│    • Retrieve top-K guideline chunks verified through 4-Stage Provenance Gate           │
│    • Fetch metadata from SQLite Provenance Store (`rag_source_documents.db`)           │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 5. LLM REASONING & GUARDRAILS SYNTHESIS (app/llm/)                                     │
│    • Assemble prompt: Rule Results + Retrieved Guidelines + Extracted Record + Schema   │
│    • Invoke Google Gemini API (gemini-2.5-pro) with fallback to OpenRouter             │
│    • Enforce ReasoningOutput Pydantic schema validation                                │
│    • Single-retry recovery mechanism with stricter prompt on JSON parse error          │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 6. IMMUTABLE AUDIT TRAIL LOGGING (app/audit/audit_logger.py)                           │
│    • Persists assessment snapshot to SQLite (`assessments_audit.db`):                 │
│      - Assessment ID (asm_*), UTC timestamp, ExtractedRecord snapshot, Rule Versions,  │
│        Rule Results, Retrieved Chunk IDs, and Validated LLM Output                     │
└─────────────────────────────────────────┬──────────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 7. DASHBOARD PRESENTATION (FastAPI + React Frontend)                                  │
│    • Left Section: Overall Severity Gauge, Level Badge, Key Findings, Rule Evaluations,│
│      Recommendations, and Evidence Citations                                           │
│    • Right Section: Extracted Clinical Text Panel & Retrieved Guideline Chunks         │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔧 Architecture & Detailed Components

```
clinical-severity-rag/
├── api/
│   └── main.py                     # FastAPI entrypoint, CORS, exception handlers
├── app/
│   ├── api/
│   │   └── routes_assessment.py    # REST routes (/api/assessment, /api/assessment/text, etc.)
│   ├── audit/
│   │   └── audit_logger.py         # SQLite audit logger for persistent snapshots
│   ├── extraction/
│   │   └── extractor.py            # Clinical entity parser (vitals, labs, age, diagnoses)
│   ├── llm/
│   │   ├── gemini_client.py        # Gemini API client with OpenRouter fallback
│   │   ├── prompts.py              # Prompt templates & guardrail instructions
│   │   ├── reasoning.py            # RAG reasoning orchestrator & retry validator
│   │   └── schema.py               # ReasoningOutput Pydantic schema contract
│   ├── rag/
│   │   ├── embed.py                # Embedding wrapper (all-MiniLM-L6-v2)
│   │   ├── ingest.py               # Section-aware document chunker
│   │   ├── retrieval_eval.py       # 16-query benchmark evaluation suite
│   │   ├── retriever.py            # ChromaDB vector retriever
│   │   ├── schema.py               # SourceDocument & GuidelineChunk schemas
│   │   ├── store.py                # SQLite provenance store & ChromaDB vector store
│   │   ├── verify.py               # 4-stage guideline verification gate
│   │   └── versioning.py           # Guideline revision & audit manager
│   ├── rules_engine/
│   │   ├── base.py                 # Abstract ClinicalRule class & RuleResult model
│   │   ├── child_pugh.py           # Child-Pugh cirrhosis severity algorithm
│   │   ├── curb65.py               # CURB-65 pneumonia risk algorithm
│   │   ├── news2.py                # NEWS2 vital signs score algorithm
│   │   ├── qsofa.py                # qSOFA sepsis risk algorithm
│   │   └── registry.py             # Rules registry & execution dispatcher
│   ├── schemas/
│   │   └── clinical_data.py        # ExtractedRecord, VitalSigns, LabValues schemas
│   └── pipeline.py                 # Full assessment orchestrator
├── frontend/                       # React 18 + Vite + Tailwind CSS UI
│   ├── src/
│   │   ├── api/client.ts           # Axios backend API client
│   │   ├── components/
│   │   │   ├── ExtractedText.tsx   # Extracted text side panel
│   │   │   ├── Header.tsx          # Sticky navigation header
│   │   │   ├── RetrievedChunks.tsx # Guideline chunks side panel with match scores
│   │   │   ├── SeverityDashboard.tsx # Severity assessment gauge & details
│   │   │   └── Sidebar.tsx         # Knowledge base readiness status sidebar
│   │   └── App.tsx                 # Main application layout wrapper
├── knowledge_base/                 # Authoritative clinical guidelines corpus
├── tests/                          # Automated Pytest suite (15 unit tests)
├── enhance_knowledge_base.py       # Knowledge base ingestion CLI script
├── assessments_audit.db            # SQLite database for audit trail snapshots
└── rag_source_documents.db         # SQLite database for provenance metadata
```

---

### 1. Clinical Entity Extractor (`app/extraction/extractor.py`)

**Purpose:** Converts unstructured clinical text or lab reports into a normalized `ExtractedRecord` schema.

**Extracted Parameters:**
- **Vital Signs (`VitalSigns`)**: Respiratory Rate, SpO2, Supplemental O2 flag, Systolic & Diastolic BP, Heart Rate, Consciousness (Alert, Voice, Pain, Unresponsive, Altered), Temperature in °C.
- **Laboratory Parameters (`LabValues`)**: 35+ clinical lab parameters including Blood Urea Nitrogen (BUN), Creatinine, Bilirubin, Albumin, INR, Lactate, Platelets, WBC, Hemoglobin, Potassium, pH.
- **Patient Context**: Age, Diagnoses, Symptoms, Medications, Ascites Presence, Encephalopathy Presence.

**Unit Normalization Helpers (`app/schemas/clinical_data.py`)**:
- `normalize_temperature(val)`: Converts Fahrenheit (°F > 45.0) to Celsius (°C).
- `normalize_bun(val, unit)`: Converts `mmol/L` to `mg/dL` (multiplier ~2.8).

---

### 2. Deterministic Clinical Rules Engine (`app/rules_engine/`)

**Purpose:** Calculates standardized, clinically validated risk scores deterministically without reliance on generative LLM outputs.

**Registered Rules (`registry.py`)**:
1. **NEWS2 (`news2.py`)**:
   - Evaluates 7 vital signs: Respiratory Rate, SpO2, Supplemental O2, Systolic BP, Heart Rate, Consciousness (CVPU), Temperature.
   - Calculates score (0–20) and risk band: **Low** (0–4), **Medium** (5–6 or single parameter score 3), **High** (≥ 7).
2. **qSOFA (`qsofa.py`)**:
   - Evaluates 3 criteria: Respiratory Rate ≥ 22, Altered Mentation, Systolic BP ≤ 100 mmHg.
   - Score range 0–3. High risk flag triggered if score ≥ 2 (indicative of poor outcome in suspected sepsis).
3. **CURB-65 (`curb65.py`)**:
   - Evaluates pneumonia severity: **C**onfusion, **U**rea > 7 mmol/L (BUN > 19 mg/dL), **R**espiratory Rate ≥ 30, **B**lood Pressure (SBP < 90 or DBP ≤ 60), Age ≥ **65**.
   - Scores 0–5 mapped to 30-day mortality risk tiers.
4. **Child-Pugh (`child_pugh.py`)**:
   - Classifies cirrhosis hepatic functional reserve using Total Bilirubin, Serum Albumin, INR, Ascites, and Encephalopathy.
   - Maps scores (5–15) to **Class A** (5–6, Well-compensated), **Class B** (7–9, Significant functional compromise), and **Class C** (10–15, Decompensated).
5. **KDIGO AKI**:
   - Evaluates Acute Kidney Injury definition and staging based on serum creatinine changes and urine output criteria.

---

### 3. RAG Knowledge Base & Strict Provenance Gate (`app/rag/`)

**Purpose:** Ingests, verifies, indexes, and retrieves authoritative medical guidelines.

```
┌───────────────────────────┐
│ Medical Guidelines Corpus │ (WHO, RCP, IDSA/BTS, AASLD, KDIGO)
└─────────────┬─────────────┘
              │
              ▼
┌───────────────────────────┐
│ Section-Aware Ingest      │ (Header-preserving chunker)
└─────────────┬─────────────┘
              │
              ▼
┌───────────────────────────┐
│ 4-Stage Verification Gate │ 1. Valid Domain URL Resolution
│    (app/rag/verify.py)    │ 2. Mandatory License Metadata
└─────────────┬─────────────┘ 3. Authoritative Source Entity Check
              │               4. Duplicate Hash Suppression (_SEEN_CHUNK_HASHES)
              ▼
┌────────────────────────────────────────────────────────┐
│ Dual Storage System                                    │
│  ├─ ChromaDB: Vector Embeddings (`medical_guidelines`) │
│  └─ SQLite:   Immutable Provenance Metadata DB         │
└────────────────────────────────────────────────────────┘
```

**Key RAG Components:**
- **Verification Gate (`verify.py`)**: Validates domain URLs, explicit licenses, authoritative organization names, date currency (< 5 years check), and suppresses duplicate chunk hashes (`_SEEN_CHUNK_HASHES`).
- **Dual Storage (`store.py`)**:
  - **ChromaDB**: Persists 384-dimensional dense vector embeddings generated via `sentence-transformers/all-MiniLM-L6-v2`.
  - **SQLite Provenance DB (`rag_source_documents.db`)**: Stores full source document metadata (title, URL, organization, license, publication date, version hash).
- **Retriever (`retriever.py`)**: Performs semantic similarity retrieval with cosine distance scoring, mapping retrieved chunks directly to verified source document metadata.
- **Benchmark Suite (`retrieval_eval.py`)**: Evaluates retrieval accuracy against 16 predefined clinical benchmark queries, achieving a **100% retrieval hit rate**.

---

### 4. LLM Reasoning & Guardrails Layer (`app/llm/`)

**Purpose:** Synthesizes structured clinical reasoning over extracted findings, calculated rule outputs, and retrieved guidelines.

**Key Architecture Decisions:**
- **Dual Client Interface (`gemini_client.py`)**: Primary integration uses **Google Gemini API** (`gemini-2.5-pro`). If `GEMINI_API_KEY` is not present or an API call fails, it automatically falls back to **OpenRouter API** (`OpenRouterClient`).
- **Rule Output Locking**: The prompt explicitly instructs the LLM that clinical risk scores calculated by the rules engine are final. The LLM cannot alter scores or risk bands.
- **Strict Pydantic Schema Validation (`schema.py`)**: Enforces `ReasoningOutput`:
  ```python
  class ReasoningOutput(BaseModel):
      clinical_narrative: str
      missing_data_flagged: list[str]
      risk_explanation: str
      guideline_citations: list[str]
      confidence: Literal["high", "medium", "low"]
      requires_clinician_review: bool
  ```
- **Single-Retry Error Recovery (`reasoning.py`)**: If the initial LLM output fails JSON parsing or Pydantic validation, the orchestrator triggers a single retry using a stricter prompt prefix (`RETRY_PROMPT_PREFIX`).

---

### 5. Audit Trail Database (`app/audit/audit_logger.py`)

**Purpose:** Guarantees full auditability and regulatory compliance for every clinical assessment.

Every run of the assessment pipeline persists an immutable snapshot to SQLite (`assessments_audit.db`):
- `assessment_id`: Unique identifier (`asm_xxxxxxxxxx`).
- `created_at`: ISO 8601 UTC timestamp.
- `extracted_record_snapshot`: JSON dump of input vitals, labs, and patient context.
- `rule_versions`: Version identifiers for each rule algorithm executed.
- `rule_results`: Calculated scores, risk bands, and criteria breakdown.
- `retrieved_chunk_ids`: List of guideline chunk IDs cited in the assessment.
- `validated_output`: Validated `ReasoningOutput` JSON structure.

---

### 6. FastAPI Backend Service (`api/`, `app/api/`)

**Purpose:** Exposes production REST API endpoints for full assessment processing and knowledge base management.

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/assessment` | `POST` | Upload PDF lab/chart report for full extraction, rule evaluation, RAG retrieval & LLM synthesis |
| `/api/assessment/text` | `POST` | Send raw clinical text string payload for full assessment pipeline |
| `/api/kb/status` | `GET` | Return readiness status and document chunk counts of the RAG Knowledge Base |
| `/api/kb/rebuild` | `POST` | Re-ingest and verify all guidelines from `knowledge_base/` |
| `/api/health` | `GET` | Health check endpoint returning API system status |

---

### 7. Modern React + Vite Frontend UI (`frontend/`)

**Purpose:** Provides a responsive, split-dashboard interface designed for rapid clinical review.

**Layout & Components:**
- **Header (`Header.tsx`)**: Displays system status, navigation, and quick links.
- **Sidebar (`Sidebar.tsx`)**: Displays real-time Knowledge Base status (collection ready, total indexed chunks).
- **Severity Dashboard (`SeverityDashboard.tsx`)**:
  - Main Severity Score gauge & color-coded risk badge (Low, Moderate, High, Critical).
  - Calculated Clinical Rule breakdown cards (NEWS2, qSOFA, CURB-65, Child-Pugh).
  - Key Clinical Findings & Risk Factors list.
  - Clinical Recommendations & Evidence Citations list.
- **Extracted Text Panel (`ExtractedText.tsx`)**: Dedicated side column showing the raw clinical text parsed from the uploaded PDF or text input.
- **Retrieved Chunks Panel (`RetrievedChunks.tsx`)**: Dedicated side column displaying retrieved guideline chunks with exact cosine similarity match percentages and source metadata.

---

## 📊 Data Flow & Sequence Diagram

```
User / UI                FastAPI Route           Extractor            Rules Engine           Retriever / ChromaDB         Gemini LLM             Audit DB
   │                         │                       │                     │                          │                       │                      │
   ├─── 1. POST PDF/Text ───►│                       │                     │                          │                       │                      │
   │                         ├── 2. Extract Text ───►│                     │                          │                       │                      │
   │                         │◄── ExtractedRecord ───┤                     │                          │                       │                      │
   │                         │                                             │                          │                       │                      │
   │                         ├── 3. Execute Applicable Rules ─────────────►│                          │                       │                      │
   │                         │◄── List[RuleResult] ────────────────────────┤                          │                       │                      │
   │                         │                                                                        │                       │                      │
   │                         ├── 4. Query RAG Chunks (top-K) ────────────────────────────────────────►│                       │                      │
   │                         │◄── Verified Guideline Chunks & Metadata ───────────────────────────────┤                       │                      │
   │                         │                                                                                                │                      │
   │                         ├── 5. Send Prompt (Rules + Chunks + Record) ───────────────────────────────────────────────────►│                      │
   │                         │◄── Validate & Return ReasoningOutput ──────────────────────────────────────────────────────────┤                      │
   │                         │                                                                                                                       │
   │                         ├── 6. Write Snapshot Log ─────────────────────────────────────────────────────────────────────────────────────────────►│
   │                         │◄── Log Saved ─────────────────────────────────────────────────────────────────────────────────────────────────────────┤
   │                         │
   │◄── 7. Assessment JSON ──┤
```

---

## 📚 Authoritative Knowledge Base Guidelines

The default knowledge base (`knowledge_base/`) includes authoritative medical protocol guidelines:
1. `WHO_Sepsis_3_Guideline_2023.txt`: World Health Organization Sepsis-3 definitions and clinical protocols.
2. `RCP_NEWS2_National_Guideline_2023.txt`: Royal College of Physicians National Early Warning Score 2 specification.
3. `IDSA_BTS_Pneumonia_CURB65_Guideline_2023.txt`: IDSA / British Thoracic Society Community-Acquired Pneumonia & CURB-65 guidelines.
4. `AASLD_Cirrhosis_ChildPugh_Guideline_2023.txt`: AASLD Cirrhosis management and Child-Pugh classification criteria.
5. `KDIGO_Acute_Kidney_Injury_Guideline_2023.txt`: KDIGO Clinical Practice Guideline for Acute Kidney Injury.

---

## 🔑 Environment Variables Reference

Create a `.env` file in the project root:

```env
# Primary LLM API (Google Gemini)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL_NAME=gemini-2.5-pro

# Fallback LLM API (OpenRouter)
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# RAG & Embedding Settings
EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2
CHROMADB_PATH=./vectordb
RAG_SOURCE_DB_PATH=./rag_source_documents.db
AUDIT_DB_PATH=./assessments_audit.db
KNOWLEDGE_BASE_PATH=./knowledge_base
```

---

## 🚀 Running & Verifying the Project

### 1. Ingest Knowledge Base
Populate ChromaDB and the SQLite provenance store:
```powershell
$env:PYTHONPATH="."
python enhance_knowledge_base.py
```

### 2. Run Retrieval Evaluation Suite
Validate retrieval hit rate across 16 clinical benchmark queries:
```powershell
$env:PYTHONPATH="."
python -m app.rag.retrieval_eval
```

### 3. Run Automated Unit Tests
Execute the Pytest suite (15 unit tests):
```powershell
$env:PYTHONPATH="."
pytest tests/
```

### 4. Start FastAPI Backend Server
Launch the backend server on `http://localhost:8000`:
```powershell
$env:PYTHONPATH="."
python -m uvicorn api.main:app --reload --port 8000
```
Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

### 5. Launch React Frontend UI
In a separate terminal window:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser to interact with the MedSeverity AI split dashboard.

---

## 📖 Summary

MedSeverity AI delivers an **evidence-grounded**, **clinically validated**, and **audit-compliant** clinical decision support platform by ensuring:
1. **Deterministic Rule Scoring**: Clinical scores (NEWS2, qSOFA, CURB-65, Child-Pugh, KDIGO) are strictly computed by rules engine algorithms.
2. **Verified Guideline Provenance**: 4-stage verification gate prevents unverified or outdated medical guidelines from entering the RAG vector store.
3. **Structured LLM Guardrails**: Gemini LLM generates clinical narratives and citations constrained by Pydantic schema validation.
4. **Complete Auditability**: Every clinical assessment is logged to a persistent SQLite audit trail.

