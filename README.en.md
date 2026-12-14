<!-- study-only-notice -->
> [!IMPORTANT]
> **学习用途声明 / Study-Only Notice**
>
> 本仓库仅用于个人学习与记录，内容均为个人学习笔记，不构成正式文档或教学材料。如需使用、引用或转载，请先通过邮箱 **3201344892@qq.com** 联系我取得授权；**禁止将本仓库内容用于任何比赛、竞赛或类似活动**。详见 [NOTICE.md](NOTICE.md) 与 [LICENSE](LICENSE)。
>
> This repository is for personal study and note-taking only. All content is personal study notes, not official documentation or teaching material. Please contact **3201344892@qq.com** before using, quoting, or reposting any content. **Use in any competition, contest, or similar event is strictly prohibited.** See [NOTICE.md](NOTICE.md) and [LICENSE](LICENSE).

---

# Anjuqian · A Micro Legal Interrogation Agent

> A "micro legal interrogation agent" that does exactly one thing: rental contracts.
> Give it a contract and it answers line by line — **what is wrong, what is the legal basis, how big the risk is, how to fix it, and how to negotiate.**

> ⚠️ Not legal advice. For serious disputes, consult a licensed lawyer or local legal aid.

中文版见 [README.md](./README.md)。

---

## 1. What it is

Not a general-purpose legal chatbot, but a legal interrogation agent that is **narrow-scope, verifiable, and actionable**:

```text
Contract photo / text
  → clause segmentation
  → rule-based pre-screen
  → statute retrieval (BM25 + BGE)
  → LLM interrogation per clause
  → quote / statute / citation verification
  → risk report + negotiation scripts
```

It answers four kinds of questions:

| What the user asks | What the agent delivers |
|---|---|
| What is wrong with this contract? | Risk report: original text + statute + consequence + suggested revision |
| What does this clause actually mean? | Clause explanation + legal basis |
| The landlord refuses to change it — what now? | Three scripts: friendly / firm / fallback |
| My deposit is being withheld — what can I do? | Evidence checklist + negotiation / complaint path |

**Mobile / multi-page:** camera capture plus album/file picker; multi-image selection and desktop folder drag-and-drop (page-by-page OCR in filename order); safe-area support; 16px inputs to prevent iOS zoom.

**Not in scope:** finding apartments, signing, payments, guarantees, matching lawyers, general legal advice.

> The long-term goal is not "general legal Q&A", but to grow from this rental-contract wedge into a **verifiable, executable, auditable** large legal agent.
> Roadmap and boundaries: [VISION.md](VISION.md).

---

## 2. What happens during one interrogation

```mermaid
sequenceDiagram
    participant U as User
    participant W as React / QMuse
    participant A as FastAPI
    participant O as RapidOCR
    participant R as Rules + retrieval
    participant L as DeepSeek
    participant V as Verification

    U->>W: Photo / upload contract
    W->>A: POST /api/ocr
    A->>O: Image / PDF
    O-->>A: Text
    A-->>W: Contract text (editable)
    U->>W: Confirm rent / deposit / lease term
    W->>A: POST /api/review
    A->>R: Segment clauses + rule pre-screen + BM25/BGE retrieval
    R-->>A: Candidate statutes + rule hints
    A->>L: Current clause + candidate statutes + fields
    L-->>A: findings JSON
    A->>V: Verify quote / support / law_refs
    V-->>A: Pass / downgrade / drop
    A-->>W: Score + findings
    U->>W: Generate negotiation scripts
    W->>A: POST /api/negotiate
    A->>L: findings
    L-->>A: Three scripts
    A-->>W: friendly / firm / fallback
```

Key principle: **the model only handles semantic judgment; code handles reproducible facts.**

| Who | Does what | Why |
|---|---|---|
| Code | Segmentation, amount/term math, missing-clause detection, statute retrieval, citation checks | Must be reproducible and testable |
| LLM | What this clause really says, how much it affects the tenant, how to fix it | Semantic judgment |
| Verification layer | Is the quote in the original text, does the statute exist, is the support checkable | Anti-fabrication |
| User | Confirm monthly rent / deposit / lease term / city | OCR makes mistakes; key fields need human confirmation |

---

## 3. Architecture

```mermaid
flowchart TB
    subgraph CLIENT["Presentation"]
        W["React + Vite<br/>camera / editing / report / scripts"]
    end

    subgraph API["API layer · FastAPI"]
        H["/api/health"]
        O["/api/ocr"]
        R["/api/review"]
        N["/api/negotiate"]
    end

    subgraph CORE["Capability layer"]
        S["Clause segmentation<br/>segmenter"]
        K["Rule engine<br/>14 risk categories / 11 check groups"]
        Q["Retrieval<br/>BM25 + BGE + city filter"]
        P["LLM orchestration<br/>per-clause interrogation + JSON"]
        V["Verification<br/>quote / citation / support"]
        D["Dedupe / severity calibration / scoring"]
    end

    subgraph DATA["Knowledge and data"]
        L[("Statute library 1560 items<br/>Civil Code / regulations / interpretations / local rules")]
        E[("4 cases")]
        G[("5 gold sets / 60 items")]
    end

    W --> H & O & R & N
    O --> OCR["RapidOCR"]
    R --> S --> K --> Q --> P --> V --> D
    Q --> L
    P --> LLM["DeepSeek API"]
    D --> W
    N --> LLM
```

Design principle: **thin agent, thick capabilities.**

- No multi-agent: one main line; splitting it only adds latency and failure points;
- No fixed workflow: which clauses to review and whether to revise them is decided by rules + LLM together;
- No fine-tuning: 5 contracts and 60 gold items are not enough; rely on prompt + rules + retrieval first;
- No blind faith in vectors: BM25 is the default, BGE is an optional reranker, and it stays off until A/B proves it.

---

## 4. Stack and why

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 18 + Vite | Heavy camera/OCR/editing/report interaction; QMuse also requires React |
| Backend | FastAPI | Python ecosystem runs OCR/BGE; lightweight API |
| OCR | RapidOCR + onnxruntime | Local, free, good enough for printed Chinese; handwriting fails, so the original text is editable |
| Segmentation | Rules + Chinese heading levels | Contracts use "Article X / I. / 1." hierarchies; segment correctly before reviewing |
| Rules | 14 risk categories, 11 check groups | Missing clauses, out-of-range amounts/terms/ratios, one-sided clauses — reproducible |
| Retrieval | BM25; optional BGE-small-zh | BM25 catches keywords, BGE catches semantics; filtered by city |
| Model | DeepSeek `deepseek-chat` | Chinese legal reasoning; OpenAI-compatible, switching models only changes BASE_URL |
| Verification | Local quote/citation/support | Stops the model from inventing quotes or statutes |
| Privacy | Skip preamble, safe_fields | Names/phones/ID numbers never enter the prompt or the report |
| Tests | `unittest`, 57 tests | Rules/segmentation/verification/dedupe/LLM client are all testable offline |

---

## 5. Knowledge base

| Category | Items |
|---|---|
| Civil Code (full text) | 1260 |
| State Council "Housing Rental Regulation" (effective 2025-09-15) | 50 |
| Contract Part judicial interpretation (effective 2023-12-05) | 69 |
| Urban housing lease judicial interpretation (2020 revision) | 16 |
| Beijing housing rental regulation | 75 |
| Guangzhou housing rental rules | 24 |
| Shanghai housing rental regulation | 66 |
| **Total** | **1560** |

- Retrieval filters on `fields.city`: national statutes + local rules for the contract's city;
- Every entry has `needs_review=true`: not yet checked line by line against official PDFs/gazettes, so it must not be treated as final legal authority;
- 4 cases live in `data/laws/cases/`.

---

## 6. How to reproduce

> For the detailed version (Windows, common issues, API examples) see [docs/reproduce.md](docs/reproduce.md).

### 6.0 Environment

- Python 3.12+
- Node.js 20+
- Optional: DeepSeek API key

> On Windows, replace `bin/` with `Scripts\`.

### 6.0.1 Two ways to configure

**A. Manual setup**

Follow 6.1–6.8 below; the full version is in [docs/setup-manual.md](docs/setup-manual.md).

**B. Let an AI coding assistant do it**

Hand the repo to Codex / Claude Code / Cursor / DeepSeek Harness, tell it to read [AGENTS.md](AGENTS.md) first, then use the prompt template in [docs/ai-agent-setup.md](docs/ai-agent-setup.md).

> What matters when prompting an AI is not "please configure this for me", but: read AGENTS.md, follow the steps, run the acceptance checks, respect the prohibitions, and finally report the diff and test results.

### 6.1 Backend

```bash
git clone https://github.com/<your-username>/micro-legal-agent.git
cd micro-legal-agent

python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag]"

# Optional: BGE semantic vectors
.venv/bin/pip install -e ".[semantic]"

cp .env.example .env
# Edit .env and fill in LLM_API_KEY
```

### 6.2 OCR environment

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

> The backend looks for `.venv-ocr/Scripts/python.exe` (Windows) or `.venv-ocr/bin/python` (Linux);
> override with `OCR_PYTHON=/path/to/python`.

### 6.3 Build statute vectors (optional)

```bash
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py
```

Without vectors, retrieval automatically falls back to BM25 / TF-IDF.

### 6.4 Start the backend

```bash
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

### 6.5 Start the frontend

```bash
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

- Frontend: http://127.0.0.1:5173
- API docs: http://127.0.0.1:8000/docs

### 6.6 Run the tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Expected:

```text
Ran 57 tests
OK
```

### 6.7 CLI without the frontend

```bash
.venv/bin/python -m app.scripts.review_contract \
  --contract data/samples/sample_contract.txt \
  --no-llm
```

### 6.8 Call the API directly

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"text":"contract body...","fields":{"city":"Guangzhou","rent_monthly":1500,"deposit":1500}}'
```

---

## 7. Evaluation

5 residential contracts, 60 gold items (single annotator, AI-assisted):

```text
precision 87%
recall    97%
high-risk 10/10
```

> This is a small sample, single annotator, AI-assisted result. It is not a benchmark and does not represent generalization accuracy.
> Protocol: [docs/eval-protocol.md](docs/eval-protocol.md); experiment records: [data/eval/](data/eval/).

Experiments tried (all off by default):

- LLM statute reranking;
- Retrieval grouped by risk category;
- BGE semantic reranking;
- Three dedupe strategies.

Conclusion: none of them consistently beat the baseline, so all are disabled by default; see `data/eval/RERANK_AB.md`, `RETRIEVAL.md`, `DEDUPE_AB.md`.

### 7.1 Synthetic-data loop (anti-leakage)

```bash
python -m app.scripts.synthetic_loop run --count 3
```

- The generator writes `public/contract` and `sealed/answer` as separate files;
- The solver only reads `public/`; code asserts there are no answer fields inside;
- The judge only reads `sealed/` + `predictions/`, and verifies the answer SHA-256 before scoring;
- This does not train weights; it auto-generates problems and auto-evaluates.

Details: [docs/synthetic-loop.md](docs/synthetic-loop.md).

> The long-term form of this loop is "train yourself": Generator–Solver–Judge, find errors automatically first, then move toward prompt/rule optimization and fine-tuning.
> Design, risks, and roadmap: [docs/self-training.md](docs/self-training.md).
> Prompt A/B notes: [docs/prompt-tuning.md](docs/prompt-tuning.md).

---

## 8. Layout

```text
anjuqian/
├─ app/
│  ├─ api/          # FastAPI
│  ├─ domain/       # categories, rules, reports
│  ├─ parsing/      # clause segmentation
│  ├─ review/       # retrieval, LLM, verification, dedupe
│  ├─ rag/          # statute loading, BM25, vectors
│  ├─ llm/          # OpenAI-compatible client
│  ├─ privacy/      # PII redaction
│  └─ scripts/      # CLI
├─ data/
│  ├─ laws/         # statutes / interpretations / cases / vectors
│  ├─ samples/      # synthetic samples; private stays out of git
│  └─ eval/         # gold sets and evaluation records
├─ docs/
├─ deploy/          # systemd / nginx
├─ scripts/         # index building, evaluation, OCR
├─ tests/
├─ web/             # React + Vite
├─ pyproject.toml
└─ .env.example
```

---

## 9. Boundaries

- Not legal advice; for high-risk clauses, consult a lawyer or legal aid;
- OCR is unreliable on handwritten digits, hence "editable contract text + field confirmation";
- Only 5 complete residential contracts so far; gold is single-annotator, AI-assisted;
- The statute library is still being filled in; everything is `needs_review=true`;
- No apartment hunting, signing, payment, guarantees, or lawyer matching.

---

## 10. Deployment

See [deploy/README.md](deploy/README.md).

> The QMuse cloud service is a Hono/JS cloud function and cannot run this project's Python OCR/BGE; deploy with `--cloud-mode EXTERNAL` plus an external Python backend.

---

## 11. Open source and security

- Maintainers and collaboration: [MAINTAINERS.md](MAINTAINERS.md)
- Contact: **3201344892@qq.com**
- Contributions welcome: contract samples, statutes/cases, evaluation, frontend, deployment, docs.
- [Open-source checklist](docs/open-source.md)
- Never commit `.env`, real contracts, or uploaded files; rotate any leaked key immediately.
- Security issues: [SECURITY.md](SECURITY.md).

---

## 12. Old-repo auto-setup skill

For "legacy project with code but no setup steps":

- Skill: [skills/repo-onboarding/SKILL.md](skills/repo-onboarding/SKILL.md)
- Standalone repo: https://github.com/goolw374-arch/one-click-repo-setup
- Scanner: [scripts/repo_onboard.py](scripts/repo_onboard.py)

```bash
python scripts/repo_onboard.py --repo path/to/old-repo --out SETUP_PLAN.md
```

It only performs a **read-only scan** and never runs install scripts. Output:

- Language / package manager / test commands;
- Key names in `.env.example` (values are never read);
- Docker / CI commands;
- Paths that look like hard-coded secrets;
- Questions that need a human.

An AI assistant then follows `SETUP_PLAN.md` in an isolated environment and finally hands over a PR.

Example: [docs/setup-plan-example.md](docs/setup-plan-example.md).

---

## License

[All Rights Reserved](LICENSE) · See [NOTICE.md](NOTICE.md)
