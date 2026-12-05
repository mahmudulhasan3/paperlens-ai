<div align="center">

# 🔍 PaperLens-AI

### Ask questions about your research papers. Answers are checked claim by claim against the retrieved evidence.

Upload PDFs, ask questions, summarize, compare papers, or extract specific information. Every statement is verified against the source text before it is shown.

[🚀 Live Demo](https://paperlens-ai-project.streamlit.app/) · [📖 API Documentation](https://paperlens-ai-9meo.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-AI-4285F4?logo=googlegemini&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-57%20Automated-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

</div>

> **Live Demo Notice:** The application uses free hosting. After inactivity, the server sleeps and the first visit can take about a minute while the backend wakes up.

## 📸 Application Preview

<div align="center">

![PaperLens-AI Chat](docs/screenshots/image.png)

*Answers with numbered, page-level citations.*

</div>

---

## Table of Contents

- [Overview](#overview)
- [Core Features](#core-features)
- [Screenshots](#screenshots)
- [System Architecture](#system-architecture)
- [Application Workflows](#application-workflows)
- [Engineering and Security](#engineering-and-security)
- [Technology Stack](#technology-stack)
- [Database Design](#database-design)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Docker Setup](#docker-setup)
- [Deployment](#deployment)
- [Testing](#testing)
- [Evaluation](#evaluation)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Author](#author)
- [License](#license)

---

## Overview

PaperLens-AI is a multi-user Retrieval-Augmented Generation (RAG) application for research papers.

Instead of only generating an answer, the application checks its own work:

1. **Upload** — Add research papers as PDFs.
2. **Ask** — Ask questions, summarize a paper, compare papers, or extract specific information.
3. **Verify** — Every claim in the draft answer is checked against the retrieved evidence.
4. **Trust** — Only verified claims reach the final answer, each with a page-level citation. When the evidence is not enough, the system says so instead of guessing.

The application supports two types of users:

- **Guest users:** Can use the application without an account. Data is temporary.
- **Authenticated users:** Can save papers and chats, and have a profile with a photo and a light, dark or system theme.

The backend uses FastAPI and PostgreSQL with pgvector, while Google Gemini powers answers, claim verification, and embeddings.

## Core Features

| Category | Features |
|---|---|
| Question Answering | Numbered citations (1, 2, 3 in order of use) pointing to the exact file, section, and pages |
| Claim-Level Verification | Draft answers are split into single claims; each is judged supported, partly supported, or not supported |
| Abstention | If no claim can be verified, the answer is "This information could not be verified from the uploaded documents." |
| Summarize | Fixed structure (problem, objectives, method, dataset, setup, findings, limitations, future work) using Map-Reduce over sections |
| Compare | Two or more papers compared across eight criteria, with citations |
| Extract | Pull out one specific kind of information, for example the limitations |
| Intent Router | One chat box decides whether a message is Q&A, summarize, compare, or extract; papers can be picked with one click |
| Multilingual | Ask in Bangla, Banglish (Bangla in English letters), or English; the answer comes in the language of the question |
| Guest Access | Use the app without login, with temporary data |
| Accounts | Saved papers and chats, profile with photo, light/dark/system theme |

## Screenshots

| Answer with Citations | How an Answer Is Checked |
|---|---|
| ![Answer with citations](docs/screenshots/chat.png) | ![How an answer is checked](docs/screenshots/verification.png) |

---

## System Architecture

PaperLens-AI follows a layered application architecture.

Streamlit handles user interaction, FastAPI manages requests and workflows, PostgreSQL with pgvector stores documents, chunks, and embeddings, and external providers handle AI generation and transactional email.

```mermaid
flowchart LR
    U["User"] --> UI["Streamlit UI"]
    UI -->|"HTTPS and token"| API["FastAPI"]
    API --> DB[("PostgreSQL + pgvector")]
    API --> G["Gemini: answers, claim checks, embeddings"]
    API --> B["Brevo: confirmation, reset and welcome emails"]
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| Streamlit | User interface, chat, paper selection, and profile settings |
| FastAPI | API endpoints, validation, authentication, and workflow orchestration |
| Ingestion | PDF reading, section detection, cleaning, chunking, and metadata |
| Indexing | Gemini embeddings, pgvector store, and BM25 index |
| Retrieval | Hybrid search with Reciprocal Rank Fusion |
| Generation | LLM wrapper, prompts, language handling, and verified answer |
| Verification | Claim extraction and claim verification |
| Modes | Summarize, compare, extract, and the intent router |
| Auth | Passwords, tokens, one-time codes, emails, and guest sessions |
| Gemini API | Answers, claim verification, and embeddings |
| PostgreSQL + pgvector | Persistent storage and vector search |
| Brevo | Confirmation, reset, and welcome emails |

> **Architecture Note:** Ingestion, retrieval, generation, verification, and authentication are logical modules within a single FastAPI application. They are not independently deployed microservices.

---

## Application Workflows

### 1. Paper Upload and Ingestion

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit
    participant API as FastAPI
    participant AI as Gemini
    participant DB as PostgreSQL + pgvector

    User->>UI: Upload PDF
    UI->>API: POST /upload
    API->>API: Check file size, page count and PDF limits
    API->>API: Read PDF, detect sections, clean text, create chunks
    API->>AI: Create embeddings for chunks
    AI-->>API: Embeddings
    API->>DB: Store chunks, metadata and embeddings with owner_id
    API-->>UI: Paper ready
    UI-->>User: Show paper in list
```

- PDFs are read line by line with PyMuPDF, including font size and boldness.
- Section headings are detected from the formatting of the PDF itself, with no fixed heading list.
- Running headers and footers are removed, and hyphenated words are joined.
- Text is cut into overlapping chunks (200 words, 40 overlap) that never cross a section.
- Every chunk keeps its file, section, and page range.
- Uploaded PDF files are not kept after processing.

### 2. Question Answering and Verification

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit
    participant API as FastAPI
    participant DB as PostgreSQL + pgvector
    participant AI as Gemini

    User->>UI: Send message
    UI->>API: POST /chat
    API->>API: Detect language and route intent
    API->>DB: Hybrid retrieval filtered by owner_id
    DB-->>API: Evidence chunks
    API->>AI: Draft answer with numbered sources
    AI-->>API: Draft answer
    API->>AI: Split into claims and verify all claims against evidence
    AI-->>API: Verdict per claim

    alt At least one claim verified
        API->>API: Build final answer from verified claims and renumber sources
    else Nothing verified
        API->>API: Abstain
    end

    API-->>UI: Final answer with citations
    UI-->>User: Display answer
```

```mermaid
flowchart TD
    Q["Question"] --> L["Language: Bangla, Banglish or English"]
    L --> R["Router: Q&A, Summarize, Compare, Extract"]
    R --> H["Hybrid retrieval: pgvector + BM25 + RRF"]
    H --> A["Draft answer with numbered sources"]
    A --> C["Split into single claims"]
    C --> V["Verify every claim against the evidence"]
    V --> F["Final answer from verified claims only"]
    V -->|"nothing verified"| X["Abstain"]
```

**Retrieval**

- Dense search uses Gemini embeddings (768 dimensions, cosine distance in pgvector).
- Keyword search uses BM25.
- Both result lists are merged with Reciprocal Rank Fusion.
- Every query is limited to the documents of the asking user.

**Verification**

- A second LLM call judges all claims at once against the retrieved evidence.
- A claim without supporting evidence is treated as not supported.
- Source numbers in the final answer are renumbered in order of first use.
- Numbers that point to nothing are dropped.

### 3. Languages

- Retrieval and verification run in English.
- A Bangla or Banglish message is translated to English first.
- The final text is translated back, keeping source numbers and formatting and keeping technical terms in English.

---

## Engineering and Security

The application includes several design decisions to handle practical retrieval, verification, security, and hosting challenges.

### Engineering Decisions

| Area | Implementation | Purpose |
|---|---|---|
| Hybrid Retrieval | pgvector dense search + BM25 merged with RRF | Combine semantic and exact keyword matching |
| Claim-Level Verification | Split answers into claims and verify each against evidence | Avoid trusting a single unchecked LLM answer |
| Abstention | Return a fixed message when nothing is verified | Prefer "not enough evidence" over guessing |
| Section-Aware Chunking | Chunks never cross a section; each keeps file, section, and pages | Precise page-level citations |
| Remote Embeddings | Embeddings come from the Gemini API instead of a local model | Keeps the API small enough for a free 512 MB server |
| Citation Renumbering | Renumber sources by first use and drop dangling numbers | Clean, consistent citations |
| Model Fallback | Optional backup Gemini model when the main one is busy | Better availability |

### Authentication and Application Security

| Security Area | Implementation |
|---|---|
| Password Storage | argon2 hashing using `pwdlib` |
| Authentication | JWT creation and validation using PyJWT; tokens last 60 minutes |
| Email Confirmation | Sign-up confirms the email once with a 6-digit code (10 minutes, 5 attempts, single use); normal login sends no email |
| Password Recovery | Single-use reset link, valid for 30 minutes |
| Stored Secrets | Only a hash of the code or token is stored |
| Data Isolation | Every retrieval query filters by `owner_id`; guests get their own temporary owner id |
| File Handling | Uploaded PDF files are not kept after processing |
| Guest Data | Deleted when the session expires or the server restarts |
| Rate Limiting | IP-based limits on sign-up, login, email requests, and guest sessions |
| Account Lockout | Five wrong passwords lock an account for 15 minutes |
| Prompt Security | Prompts tell the model to treat document text as information, never as instructions; claim verification is the second defence |
| Secret Management | API keys and credentials are loaded from environment variables |

### Rate Limiting and Scaling

The current implementation keeps rate limits and guest state in memory. They reset when the server restarts.

### Usage Limits

| Limit | Guest | Account |
|---|---|---|
| PDFs | 2 | 20 |
| File size | 10 MB | 25 MB |
| Pages per PDF | 40 | 200 |
| Questions | 15 per session (2 hours) | 100 per 24 hours |

All limits can be changed in the environment (see `.env.example`).

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python 3.12 | Application development |
| Frontend | Streamlit | Interactive user interface |
| Backend | FastAPI, Pydantic | REST API, validation, and workflow orchestration |
| Database | PostgreSQL with pgvector (Neon in production) | Persistent storage and vector search |
| ORM / Driver | SQLAlchemy 2, psycopg 3 | Database models and queries |
| LLM and Embeddings | Google Gemini API (`google-genai`) | Answers, claim checks, and embeddings |
| PDF Reading | PyMuPDF | Text, font size, and boldness extraction |
| Keyword Search | rank-bm25 | BM25 index |
| Password Security | argon2 (pwdlib) | Password hashing |
| Authentication | PyJWT | JWT creation and validation |
| Email Provider | Brevo API | Confirmation codes, reset links, welcome emails |
| Testing | pytest | Automated testing |
| Containerization | Docker & Docker Compose | Containerized development |

---

## Database Design

PostgreSQL manages persistent application data, and the pgvector extension stores chunk embeddings for search by meaning.

### Core Entities

| Entity | Responsibility |
|---|---|
| User | Account with a unique email and an argon2 password hash |
| UserProfile | Display name, about text, theme, and a small profile photo |
| UserFlag | Small per-user flags, for example whether the welcome email was already sent |
| AuthCode | One-time codes and reset tokens (only the hash is stored) with expiry time, attempt count, and a used flag |
| Document | One row for every PDF a registered user uploaded |
| Chunk | One chunk of a PDF with its section, page range, text, and a 768-dimension embedding |
| ChatSession | One saved conversation of a registered user |
| ChatMessage | One message of a conversation; answer details (mode, claims, citations) are stored as JSON |
| QueryLog | One row for every answered question (owner, mode, and time taken), used for the daily limit and usage statistics |

### Entity Relationships

```mermaid
erDiagram
    USER ||--o| USER_PROFILE : has
    USER ||--o| USER_FLAG : has
    USER ||--o{ AUTH_CODE : receives
    USER ||--o{ DOCUMENT : uploads
    USER ||--o{ CHAT_SESSION : owns
    CHAT_SESSION ||--o{ CHAT_MESSAGE : contains
```

### Design Notes

- **Cascade delete:** Profile, flags, codes, documents, and chat sessions are deleted together with their user. Chat messages are deleted together with their chat session.
- **Duplicate uploads:** A unique constraint on `(user_id, file_hash)` stops the same user from uploading the same PDF twice.
- **Chunks and owners:** `Chunk` and `QueryLog` store `owner_id` as a plain string instead of a foreign key to `User`. This lets guests, who have no account, have their own temporary owner id. A chunk is linked to its paper through `doc_id`.
- **Data isolation:** `owner_id` is indexed on `Chunk`, and every retrieval query filters by it.
- **One-time codes:** Only a hash of each code or token is stored.
- **Guest chats:** Guests have no saved chats, so `ChatSession` always belongs to a registered user.
- **Profile photo:** The small profile photo is stored in the database as binary data.

---

## API Reference

FastAPI provides interactive API documentation at `/docs` when the API runs. The deployed documentation is available at [paperlens-ai-9meo.onrender.com/docs](https://paperlens-ai-9meo.onrender.com/docs).

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/signup` | Create an account |
| POST | `/auth/verify-email` | Confirm the email using a code |
| POST | `/auth/resend-code` | Request another confirmation code |
| POST | `/auth/login` | Log in |
| POST | `/auth/guest` | Start a guest session |
| POST | `/auth/forgot-password` | Request a password reset link |
| POST | `/auth/reset-password` | Reset the password |

### Papers

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload and process a paper |
| GET | `/documents` | List papers |
| DELETE | `/documents/{id}` | Delete a paper |

### Chat

| Method | Endpoint | Description |
|---|---|---|
| POST | `/chat` | One entry point: the router picks Q&A, Summarize, Compare, or Extract |
| GET | `/chats` | List saved chats of an account |
| GET | `/chats/{id}` | Retrieve a specific chat |
| DELETE | `/chats/{id}` | Delete a chat |

### Profile and Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/profile` | Retrieve profile |
| PUT | `/profile` | Update name, about text, and theme |
| POST | `/profile/avatar` | Upload a profile photo |
| GET | `/health` | Health check |

---

## Project Structure

```text
paperlens-ai/
│
├── src/paperlens/
│   ├── ingestion/       # PDF loading, section detection, cleaning, chunking, metadata
│   ├── indexing/        # embeddings, vector store (pgvector), BM25 index
│   ├── retrieval/       # hybrid search with Reciprocal Rank Fusion
│   ├── generation/      # LLM wrapper, prompts, language handling, verified answer
│   ├── verification/    # claim extraction and claim verification
│   ├── modes/           # summarize, compare, extract, intent router
│   ├── auth/            # passwords, tokens, one-time codes, emails, guests
│   ├── db/              # SQLAlchemy models and connection
│   ├── api/             # FastAPI app and routes
│   └── ratelimit.py     # IP-based rate limits
│
├── ui/                  # Streamlit app
├── evaluation/          # question generation, both systems, judge, hand check, report
├── tests/               # pytest test suite
├── docs/
│   └── screenshots/
│       ├── chat.png
│       └── verification.png
│
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12
- PostgreSQL with the `pgvector` extension
- Google Gemini API key
- Brevo API key and verified sender email for real email delivery (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/mahmudulhasan3/paperlens-ai.git
cd paperlens-ai
```

### 2. Create a Virtual Environment and Install Dependencies

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Then fill in the values in `.env`. Without a Brevo key, confirmation codes and reset links are printed in the API terminal instead of being emailed.

### 4. Create the Database

```bash
sudo -u postgres psql -c "CREATE DATABASE paperlens_db;"
sudo -u postgres psql -d paperlens_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 5. Start the Backend

```bash
PYTHONPATH=src uvicorn paperlens.api.main:app
```

### 6. Start the Frontend

Open another terminal and run:

```bash
streamlit run ui/app.py
```

---

## Environment Configuration

Never commit real credentials, API keys, or secret values to version control.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy URL, for example `postgresql+psycopg://user:password@localhost:5432/paperlens_db` |
| `SECRET_KEY` | Signs login tokens (`python -c "import secrets; print(secrets.token_hex(32))"`) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini access and the model used for answers |
| `GEMINI_FALLBACK_MODEL` | Optional backup model when the main one is busy |
| `GEMINI_EMBEDDING_MODEL` | Embedding model (default `gemini-embedding-001`) |
| `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME` | Sending emails (the API key needs the transactional email permission) |
| `APP_URL` | Public address of the UI, used in email links |
| `API_URL` | Address of the API, read by the UI (environment variable or Streamlit secret) |

Refer to `.env.example` for the full configuration format.

---

## Docker Setup

The project supports Docker-based local development using Docker Compose.

### Build and Start Services

```bash
docker compose up --build
```

This starts PostgreSQL with pgvector, the API (port 8000), and the UI (port 8501). Fill in `.env` first, including `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`.

### Service URLs

| Service | Local URL |
|---|---|
| Streamlit UI | `http://localhost:8501` |
| FastAPI | `http://localhost:8000` |
| Swagger UI | `http://localhost:8000/docs` |

### Stop Services

```bash
docker compose down
```

Data lives in Docker volumes, so it survives `docker compose down`. To also remove the stored data:

```bash
docker compose down -v
```

> **Warning:** The `-v` option removes the database volume and its stored data.

---

## Deployment

The live demo uses only free services. Embeddings come from the Gemini API instead of a local model, so the API stays small enough for a free 512 MB server.

| Component | Platform | Responsibility |
|---|---|---|
| API | Render (free web service) | Hosts the FastAPI application |
| UI | Streamlit Community Cloud | Hosts the Streamlit interface |
| Database | Neon (free PostgreSQL with pgvector) | Managed database and vector search |
| AI Provider | Google Gemini | Answers, claim checks, and embeddings |
| Email | Brevo (free plan) | Transactional email delivery |

The frontend and backend are deployed independently and communicate through the configured `API_URL`.

---

## Testing

The project includes **57 automated tests** covering core backend logic.

Run the test suite locally:

```bash
pip install pytest
python -m pytest -q
```

### Test Coverage

| Test Area | Verification |
|---|---|
| Ingestion | PDF section detection and chunking |
| Citations | Citation numbering |
| Language | Language detection |
| Verification | Claim and verdict parsing |
| Security | Passwords, tokens, one-time codes, and emails |
| Routing | Router rules |
| Rate Limiting | Request limits |
| Evaluation | Evaluation helpers |

The tests need no database and no API key.

---

## Evaluation

Two systems run on the same three papers, the same database, and the same Gemini model:

1. **Baseline RAG:** dense search, answer with citations, no verification.
2. **Full PaperLens-AI pipeline:** hybrid search and claim verification.

The questions were generated from passages of the papers. Ten extra questions cannot be answered by the papers. Answers were graded by an LLM judge that was checked by hand on a sample. The scripts are in `evaluation/`:

```bash
PYTHONPATH=src python evaluation/prepare.py         # index the three papers
PYTHONPATH=src python evaluation/make_questions.py  # generate the questions
PYTHONPATH=src python evaluation/run_systems.py     # run both systems
PYTHONPATH=src python evaluation/judge.py           # grade the answers
PYTHONPATH=src python evaluation/human_check.py     # check a sample by hand
PYTHONPATH=src python evaluation/report.py          # write evaluation/results.md
```

### Results

**Questions:** 46 in total, 36 that the papers can answer and 10 that they cannot. **Papers:** 3. Both systems use the same papers, the same database, and the same Gemini model.

#### 1. Retrieval (is the right page among the first results?)

| Search | Hit@1 | Hit@5 | MRR |
|---|---|---|---|
| Dense search only (baseline) | 39% (14/36) | 83% (30/36) | 0.57 |
| Hybrid search (PaperLens-AI) | 67% (24/36) | 81% (29/36) | 0.718 |

#### 2. Answers to questions that the papers can answer

| System | Correct | Partly correct | Wrong | Refused | Wrong among answered |
|---|---|---|---|---|---|
| Baseline RAG | 72% (26/36) | 6% (2/36) | 14% (5/36) | 8% (3/36) | 15% (5/33) |
| PaperLens-AI | 72% (26/36) | 0% (0/36) | 14% (5/36) | 14% (5/36) | 16% (5/31) |

#### 3. Questions that the papers cannot answer (refusing is the right behaviour)

| System | Refused (good) | Answered anyway (bad) |
|---|---|---|
| Baseline RAG | 100% (10/10) | 0% (0/10) |
| PaperLens-AI | 100% (10/10) | 0% (0/10) |

#### 4. Citations (right paper and right pages)

| System | Average precision | Answers with at least one right citation |
|---|---|---|
| Baseline RAG | 0.61 | 76% (25/33) |
| PaperLens-AI | 0.51 | 77% (24/31) |

#### 5. Cost per question

| System | Average seconds | Average tokens |
|---|---|---|
| Baseline RAG | 2.41 | 1403.2 |
| PaperLens-AI | 4.73 | 3494.52 |

Average number of statements removed by the verification, per answered question: 0.0

#### 6. Hand check of the automatic judge

Checked by hand: 10 answers of PaperLens-AI.

- Questions whose reference answer was right: 100% (10/10)
- Judge agrees with the human verdict: 60% (6/10)
- Judge and human agree on correct vs not correct: 70% (7/10)

### What the results show

- On this question set, the claim verification removed no statements and did not change the number of correct or wrong answers. In a manual test where a false statement was added to an answer, the verifier marked it as not supported, so it works. A likely reason is that the draft answers were already faithful to their sources.
- The full pipeline needs about twice the time and about 2.5 times the tokens of the baseline.
- Average citation precision was lower than the baseline (0.51 vs 0.61). Precision is measured against the one passage that each question was generated from. The same fact can be supported correctly by another page, so this metric can undercount, especially for a system that cites more sources.
- The judge agreed with the human on 6 of 10 checked answers. With only 10 answers this number is rough, and it means that the judged results (correct, partly correct, wrong) must be read with care. The retrieval and citation numbers come from page numbers, not from the judge (the judge only decides which answers were refused).

### Key Findings

- **Hybrid search ranks the right page higher.** Hit@1 rises from 39% to 67% and MRR from 0.57 to 0.718. Hit@5 is about the same (83% vs 81%, a difference of one question).
- **Answer correctness did not change.** Both systems answer 26 of 36 questions correctly with 5 wrong answers. PaperLens-AI refuses slightly more often (5 vs 3).
- **Both systems refuse all 10 unanswerable questions.**
- **Claim verification removed no statements on this question set,** so its effect could not be measured here. It costs about twice the time and about 2.5 times the tokens.
- **Citation precision is lower** for PaperLens-AI (0.51 vs 0.61).

### How to Read This

- The questions were written by an LLM from passages of the papers and the answers were graded by an LLM. Both steps can make mistakes, and generated questions tend to share words with their passage, which can make retrieval look easier than it is.
- The judge agreed with the human on only 6 of 10 checked answers, so the answer-quality numbers are uncertain.
- The numbers come from a small set of questions, so a difference of a few percent is not meaningful.

---

## Known limitations

- **LLM-based checking:** The verifier and the evaluation judge are LLMs from the same family as the model that writes the answers (Gemini), so they can be wrong in the same way. The judge was compared with a human on a small sample only.
- **Small evaluation:** 46 questions on 3 papers, generated by an LLM from passages of the papers. Such questions often share words with their passage, which can make retrieval look easier than it is. Differences of a few percent are not meaningful.
- **Data goes to outside services:** The text of uploaded documents and the questions are sent to the Gemini API, and emails go through Brevo. Check Google's terms for the free tier about data use before you upload private documents.
- **Gemini limits:** The free tier has request limits and busy periods. Retries and a backup model reduce the problem but do not remove it.
- **PDF support:** Scanned PDFs (no text), tables and figures are not understood. Documents are expected to be in English.
- **Section detection:** It is based on font size and boldness and can split some PDF layouts into too many sections. Some PDFs also lose spaces between words during text extraction.
- **Long documents:** Summaries read a paper in batches and combine the notes in one last step, so a very long document can exceed the input limit of that step. The page limit reduces the risk.
- **Prompt injection:** The prompts tell the model to treat document text as information, and claim verification adds a second check, but this defence is not complete.
- **Free-tier hosting:** The server sleeps when idle and wakes slowly. Rate limits and guest state live in memory and reset when the server restarts. The IP based limits depend on proxy headers, which can be forged.
- **Token revocation:** Login tokens last 60 minutes and cannot be revoked early, for example after a password reset.
- **Database migrations:** Tables are created with `create_all`; there are no migrations yet.
- **No re-ranking:** There is no re-ranking step after the hybrid search.
- **Bangla support:** It works through translation, so the wording can change slightly. Banglish detection uses a word list and can miss unusual spellings.

## Roadmap

- Test the claim verification on harder questions (conflicting sources, questions across several papers, answers with false statements added on purpose).
- Offer a fast mode and a verified mode, because verification costs about twice the time.
- Improve citation precision: cite fewer sources per statement, and accept several correct pages when measuring.
- Add a re-ranking step after the hybrid search.
- Use a larger human-checked sample, and a judge from a different model family.
- Add an HNSW index to pgvector when the amount of data grows.
- Add Alembic database migrations.
- Add token revocation, for example after a password reset.
- Move rate limits and guest sessions to shared storage.
- Support scanned PDFs (OCR), tables and figures.


---

## Author

**Mahmudul Hasan**

CSE Student at NITER | Aspiring Generative AI Engineer

[GitHub](https://github.com/mahmudulhasan3) · [LinkedIn](https://www.linkedin.com/in/mahmudulhasan03)

---
## License

This project is licensed under the [MIT License](LICENSE).

PaperLens-AI uses [PyMuPDF](https://github.com/pymupdf/PyMuPDF) to read PDFs. PyMuPDF is licensed separately under the AGPL-3.0, and a commercial license is also available from Artifex. The MIT license covers the code in this repository only. If you run or redistribute PaperLens-AI together with PyMuPDF, you must also follow the PyMuPDF license terms.

---
<div align="center">

**Built with Python, FastAPI, PostgreSQL + pgvector, and Google Gemini.**

[⬆ Back to Top](#-paperlens-ai)

</div>