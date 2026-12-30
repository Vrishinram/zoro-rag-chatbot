<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:090D1F,50:1E3A8A,100:06B6D4&height=210&section=header&text=ZORO%20RAG%20Dojo&fontSize=50&fontColor=FFFFFF&fontAlignY=38&desc=100%25%20Local%20FastAPI%20%2B%20Ollama%20%2B%20ChromaDB%20RAG%20Chatbot&descAlignY=58&descSize=16" width="100%" alt="ZORO RAG Dojo Banner"/>

<p>
  <strong>A real-time, privacy-first RAG chatbot inspired by Roronoa Zoro — powered by FastAPI, WebSockets, Ollama (<code>llama3.2</code> + <code>nomic-embed-text</code>), and persistent ChromaDB vector memory.</strong>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-WebSockets-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Ollama-llama3.2-000000?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama"/>
  <img src="https://img.shields.io/badge/ChromaDB-Local%20Vectors-06B6D4?style=for-the-badge" alt="ChromaDB"/>
</p>

<p>
  <a href="#-overview">Overview</a> &bull;
  <a href="#-key-features">Features</a> &bull;
  <a href="#-architecture">Architecture</a> &bull;
  <a href="#-environment-variables">Config</a> &bull;
  <a href="#-quick-start">Quick Start</a> &bull;
  <a href="#-project-structure">Structure</a>
</p>

</div>

---

## 🎯 Overview

**ZORO — Santoryu AI Swordsman &amp; RAG Dojo** digests uploaded **PDF, Excel (`.xlsx`, `.xls`), and CSV** documents into persistent **ChromaDB** memory, answers questions with **exact page/sheet/row citations**, and honestly refuses to hallucinate when information is absent from the archives — all in a calm, stoic Roronoa Zoro persona.

> [!TIP]
> Runs **100% locally** via Ollama with zero external API calls. No GPU? Switch `LLM_PROVIDER=groq` to stream `llama3.2` from Groq Cloud while keeping local ChromaDB embeddings!

---

## ✨ Key Features

| Feature | Capability |
| :--- | :--- |
| **Multi-Format Ingestion** | Page-aware **PDF** (`pypdf`), multi-sheet **Excel** (`pandas` + `openpyxl`), and row-aware **CSV** loaders |
| **Smart Chunking &amp; Dedup** | Overlapping chunks (`CHUNK_SIZE=800`, `CHUNK_OVERLAP=100`); re-uploading replaces old chunks cleanly |
| **Semantic Retrieval &amp; Citations** | `nomic-embed-text` + ChromaDB similarity (`TOP_K=4`) citing exact filenames, pages, sheets &amp; rows |
| **Honest Grounding** | Admits when the answer is not in the scrolls instead of fabricating facts |
| **Scrolls Drawer UI** | Drag-and-drop uploads, emerald blade progress bars, GSAP animations, individual delete or **BURN ALL** |
| **Optional API Key Protection** | Set `API_KEY` in `.env` to guard HTTP &amp; WebSocket routes with `X-API-Key` |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    DOC["PDF / Excel / CSV Scrolls"] --> LOAD["loader.py (Page / Sheet / Row Metadata)"]
    LOAD --> CHK["chunker.py (800 chars, 100 overlap)"]
    CHK --> EMB["embedder.py (Ollama nomic-embed-text)"]
    EMB --> VDB[("ChromaDB Persistent Store")]
    Q["User Question (WebSocket)"] --> QEMB["Embed Query"]
    QEMB --> VDB
    VDB -->|"TOP_K=4 Chunks + Citations"| LLM["Ollama llama3.2 (or Groq / OpenAI)"]
    LLM --> UI["Streamed Zoro Response + Citation Pills"]
```

---

## ⚙️ Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Local Ollama daemon URL |
| `MODEL_NAME` | `llama3.2` | Generation model name |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model name |
| `CHROMA_PATH` | `./data/chroma` | Persistent ChromaDB directory |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `100` | Chunk length &amp; overlap |
| `TOP_K` / `MAX_UPLOAD_MB` | `4` / `20` | Retrieval count &amp; upload limit |
| `LLM_PROVIDER` | `ollama` | `ollama`, `groq`, or `openai` |
| `API_KEY` | `""` | Optional passkey (`X-API-Key` / `?api_key=`) |

---

## 🚀 Quick Start

```bash
# 1. Install Ollama & pull models
ollama serve
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Clone & set up Python environment
git clone https://github.com/Vrishinram/zoro-rag-chatbot.git
cd zoro-rag-chatbot
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1 | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# 3. Launch server (http://localhost:8000)
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 4. Run end-to-end RAG verification suite
python test_rag.py
```

---

## 📁 Project Structure

```text
zoro-rag-chatbot/
├── app/
│   ├── config.py             # .env configuration loader
│   ├── main.py               # FastAPI server, WebSockets & upload endpoints
│   └── rag/
│       ├── loader.py         # PDF, Excel & CSV parsers
│       ├── chunker.py        # Overlapping text splitter
│       ├── embedder.py       # Ollama nomic-embed-text wrapper
│       ├── vectorstore.py    # ChromaDB CRUD & search
│       └── pipeline.py       # End-to-end retrieval & streaming
├── static/                   # Dark emerald UI, Scrolls Drawer, GSAP & SVG art
├── test_rag.py               # End-to-end RAG test suite
├── test_server.py            # Server smoke test
├── *_sample.py               # Standalone NLP demo scripts (BoW, TF-IDF, CBOW, Skip-gram, GloVe, FastText)
└── requirements.txt
```

<details>
<summary><strong>⚔️ Zoro Lore Dossier (Built into the UI Modal)</strong></summary>

- **Bounty**: ฿ 1,111,000,000 ("King of Hell")
- **Santoryu Katanas**: *Wado Ichimonji* (Great Grade), *Sandai Kitetsu* (Grade Blade), *Enma* (Great Grade)
- **Signature Katas**: *Rengoku Oni Giri*, *Kiki Kyutoryu: Asura*, *Sanzen Sekai*, *King of Hell, Three-Sword Serpent*

</details>

---

<div align="center">

<p><strong>Built with ⚔️ by Vrishin Ram K</strong></p>

<p>
  <a href="https://github.com/Vrishinram"><img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/></a>
  <a href="https://linkedin.com/in/vrishin-ram-k"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
  <a href="https://portfolio-vrishinrams-projects.vercel.app"><img src="https://img.shields.io/badge/Portfolio-00D4AA?style=for-the-badge&logo=googlechrome&logoColor=black" alt="Portfolio"/></a>
</p>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:090D1F,50:1E3A8A,100:06B6D4&height=90&section=footer" width="100%" alt="Footer Wave"/>

</div>
