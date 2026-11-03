# ⚔️ ZORO — Santoryu AI Swordsman & RAG Dojo

A real-time localized chatbot and **RAG (Retrieval-Augmented Generation) pipeline** inspired by **Roronoa Zoro** from *One Piece*. Powered by **FastAPI**, **WebSockets**, **Ollama (`llama3.2`)**, **Ollama (`nomic-embed-text`)**, and **ChromaDB**. 

Zoro digests your uploaded **PDF, Excel (`.xlsx`, `.xls`), and CSV** documents, stores them in persistent vector memory, answers questions with precise citations, and **honestly admits when information is missing from the ship's archives**—all without leaving character.

---

## 🗡️ Highlights & RAG Capabilities

- **100% Local & Private**: Runs entirely on your machine using Ollama and ChromaDB—no paid APIs, external cloud calls, or data leakage.
- **Roronoa Zoro Persona**: Calm, stoic, loyal crewmate demeanor; dry humor (getting lost on straight paths, craving sake, intense training), combined with martial honesty and accurate answers.
- **Multi-Format Ingestion**:
  - **PDF Documents**: Parsed page-by-page using `pypdf`, tracking page numbers for citations.
  - **Excel Spreadsheets (`.xlsx`, `.xls`)**: Reads every sheet using `pandas` and `openpyxl`, serializing rows into readable key-value sentences (`Column: value`) with sheet name and row metadata.
  - **CSV Files**: Ingested row-by-row with column context.
- **Chunking with Overlap**: Splits documents into overlapping text chunks (`CHUNK_SIZE=800`, `CHUNK_OVERLAP=100`) while preserving sentence and paragraph boundaries.
- **Deduplication on Re-upload**: Re-uploading an existing file cleanly replaces its old chunks in ChromaDB without creating duplicates.
- **Semantic Retrieval**: Queries are embedded via `nomic-embed-text` and retrieved via ChromaDB vector similarity (`TOP_K=4`).
- **Honest Answers & Citations**: Zoro cites source files, pages, and sheets/rows. If the requested information is absent from the documents, Zoro states so honestly without hallucinating.
- **Scrolls Drawer UI**: Slide-out knowledge archive panel featuring drag-and-drop file upload, indexing progress bars, document deletion, and burning all scrolls.

---

## 📁 Project Structure

```text
chatbot/
├── app/
│   ├── config.py           # Loads .env via python-dotenv (Ollama host, models, chunk sizes)
│   ├── main.py             # FastAPI server with WebSocket streaming & document endpoints
│   └── rag/
│       ├── loader.py       # Extract text & metadata from PDF, Excel, and CSV files
│       ├── chunker.py      # Split document text into chunks with overlap & IDs
│       ├── embedder.py     # Generate embeddings via Ollama nomic-embed-text
│       ├── vectorstore.py  # ChromaDB persistent vector storage (add, search, delete, list)
│       └── pipeline.py     # End-to-end RAG retrieval, prompt construction & streaming
├── data/
│   └── chroma/             # Persistent ChromaDB vector database storage
├── knowledge/              # Storage directory for uploaded source files
├── static/
│   ├── index.html          # Chat interface, Scrolls Drawer, and original SVG artwork
│   ├── style.css           # Dark theme (#0b0f0c), emerald glow, drawer styling, keyframes
│   └── script.js           # GSAP animations, WebSockets, RAG upload, citations, audio FX
├── test_rag.py             # End-to-end test suite for the complete RAG pipeline
├── .env                    # Local environment configuration
├── .env.example            # Template environment file
├── .gitignore              # Ignores .venv, venv, data/chroma, knowledge, caches
├── requirements.txt        # Dependencies with minimum versions
└── README.md               # Documentation and setup guide
```

---

## ⚙️ Environment Variables (`.env`)

| Variable | Default Value | Description |
|---|---|---|
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | URL of your local Ollama instance |
| `MODEL_NAME` | `llama3.2` | Ollama LLM model for generation |
| `EMBED_MODEL` | `nomic-embed-text` | Ollama embedding model for vectorization |
| `CHROMA_PATH` | `./data/chroma` | Persistent directory for ChromaDB database |
| `CHUNK_SIZE` | `800` | Maximum character length per text chunk |
| `CHUNK_OVERLAP` | `100` | Overlap in characters between adjacent chunks |
| `TOP_K` | `4` | Number of most relevant chunks to retrieve |
| `MAX_UPLOAD_MB` | `20` | Maximum allowed file upload size in megabytes |
| `API_KEY` | `""` | Optional access protection passkey for instances deployed from GitHub |
| `LLM_PROVIDER` | `ollama` | Provider: `ollama`, `groq`, or `openai` |
| `GROQ_API_KEY` | `""` | Optional Groq API key for cloud Llama 3.2 acceleration |
| `OPENAI_API_KEY` | `""` | Optional OpenAI API key for OpenAI-compatible endpoints |
| `TEMPERATURE` | `0.7` | Sampling temperature for the model |
| `MAX_HISTORY` | `10` | Conversation history turns sent for context |
| `ASSISTANT_NAME` | `Zoro` | Assistant persona name |
| `SYSTEM_PROMPT` | *(Zoro Persona)* | Directs Zoro's swordsman personality and RAG grounding |

---

## 🚀 Setup & Installation

### Step 1: Install Ollama & Pull Models

1. Download and install Ollama from [ollama.com](https://ollama.com).
2. Start the Ollama daemon:
   ```bash
   ollama serve
   ```
3. Pull the LLM and Embedding models:
   ```bash
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ```

---

### Step 2: Virtual Environment Setup

#### 🪟 Windows (PowerShell)

```powershell
# 1. Navigate to directory
cd d:\chatbot

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Initialize environment file (if not already created)
Copy-Item .env.example .env
```

> **PowerShell Execution Policy Tip:** If you encounter a script execution error when running `Activate.ps1`, run:  
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

#### 🪟 Windows (Command Prompt)

```cmd
cd d:\chatbot
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env
```

#### 🍎 macOS

```bash
cd /path/to/chatbot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

#### 🐧 Linux (Ubuntu / Debian / Fedora)

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
cd ~/chatbot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

---

### Step 3: Run the Application

With your virtual environment activated and Ollama running:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
or:
```bash
python -m app.main
```

Open your browser at:
👉 **[http://localhost:8000](http://localhost:8000)**

---

## 📜 How to Use the RAG Pipeline

1. **Stow Scrolls (Upload Documents)**:
   - Click the **📜 SCROLLS** button in the header or the paperclip icon in the input bar.
   - Drag and drop or browse for **PDF**, **Excel (`.xlsx`, `.xls`)**, or **CSV** files (up to 20MB).
   - Watch the green blade progress bar embed your document into ChromaDB.
2. **Query the Archives**:
   - Ask questions about the content of your files (e.g., *"What were our quarterly expenses in Q2?"*, *"Who has the highest bounty on the ship?"*, *"Summarize section 3 of the operations manual."*).
   - Zoro will reply using the retrieved context and attach source citation pills (e.g., `📜 crew_bounties.xlsx - Sheet 'Bounties' - Row 1`).
3. **Honesty Verification**:
   - Ask about something that does NOT exist in your files.
   - Zoro will verify the scrolls and honestly state that the information isn't recorded in the ship's archives.
4. **Manage Knowledge**:
   - In the **SCROLLS** drawer, view chunk counts and file sizes.
   - Click the trash icon to slash/delete an individual file, or click **BURN ALL** to wipe the entire vector store.

---

## 🧪 Automated Testing

Run the end-to-end RAG verification suite at any time:

```bash
python test_rag.py
```

This verifies:
- Ollama LLM and embedding connectivity
- PDF and Excel ingestion
- ChromaDB vector storage and semantic retrieval
- In-document question answering with citations
- Honest admission when queries are not in the documents
- Duplicate re-uploading replacing old chunks
- Document deletion and cleanup

---

## 🗝️ Installing from GitHub: API Key Security & Cloud Mode

For users who clone or deploy Zoro from GitHub onto public servers, networks, or non-GPU machines:

### 1. Protecting Your Dojo with an API Key
If you are hosting your instance on a VPS or network where you don't want unauthorized users chatting or uploading files:
1. In your `.env` file, set:
   ```env
   API_KEY=your_secret_passkey
   ```
2. Any HTTP endpoint (`/api/documents`, `/api/documents/upload`, `/api/status`) and WebSocket connection (`/ws`) will now require authentication via:
   - Header: `X-API-Key: your_secret_passkey`
   - Or URL query: `?api_key=your_secret_passkey`
3. In the UI, click the **🗝️ KEY** button in the header (or enter the key in the auto-prompt) to save your passkey in browser `localStorage`.

### 2. Cloud Fallback Mode (No GPU Needed)
If you don't have a GPU or want blistering-fast cloud inference:
1. Set in `.env`:
   ```env
   LLM_PROVIDER=groq
   GROQ_API_KEY=gsk_your_groq_api_key_here
   ```
2. Zoro will stream Llama 3.2 instantly from Groq Cloud while continuing to use local ChromaDB and `nomic-embed-text` for embeddings.

---

## ⚔️ Zoro Lore Dossier & Swords Specifications

Click the **`剣` (Sword)** button or the **header crest** in the app to open the **Zoro Character Dossier Modal**, detailing:

- **Bounty**: ฿ 1,111,000,000 ("King of Hell")
- **The Three Katanas (Santoryu)**:
  - **Wado Ichimonji (和道一文字)**: Great Grade (大業物). Inherited from Kuina; held in teeth during Santoryu.
  - **Sandai Kitetsu (三代鬼徹)**: Grade Blade (業物). Cursed blade from Kozuki Sukiyaki acquired in Loguetown.
  - **Enma (閻魔)**: Great Grade (大業物). Shimotsuki Kozaburo's masterpiece from Kozuki Oden. Cuts through to the bottom of hell and unleashes blazing emerald Conqueror's Haki.
- **Signature Katas**: *Rengoku Oni Giri*, *Kiki Kyutoryu: Asura*, *Sanzen Sekai*, and *King of Hell, Three-Sword Serpent*.
- **The Creed**: *"Nothing Happened"* — unshakeable loyalty to the captain's dream.
