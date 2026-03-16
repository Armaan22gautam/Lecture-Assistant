# 🎓 Lecture Assistant

An end-to-end lecture intelligence platform. Upload any audio or video recording of a lecture and the AI will automatically transcribe it, extract key topics, generate structured summaries, identify keywords, and build a vector store — all powered by a multi-node **LangGraph** pipeline and **Mistral AI**.

Once notes are generated, an interactive **Q&A chat** lets you ask anything about the lecture, with answers grounded in the actual content via retrieval-augmented generation (RAG). Notes can be exported as a formatted **.docx** file.

---

## ✨ Features

| Feature | Description |
|---|---|
| **Automatic Transcription** | Supports `.wav`, `.mp3`, `.mp4`, `.ogg`, `.m4a` via `faster-whisper` |
| **Intelligent Note Generation** | Multi-stage LangGraph pipeline: transcription → relevance filtering → normalization → chunking → topic detection → summarization → keyword extraction → validation → structuring |
| **Interactive Q&A Chat** | RAG-powered chat grounded in your lecture content using ChromaDB and Mistral embeddings |
| **DOCX Export** | Download structured notes as a formatted Word document |
| **FastAPI Backend** | Clean REST API separating backend logic from the Streamlit frontend |
| **Auto-Start Backend** | Streamlit app automatically launches the FastAPI server on startup |
| **Dark Blue UI Theme** | Custom professional dark interface built with Streamlit |

---

## 🏗️ Architecture

```
Streamlit Frontend (app.py)
    │
    ▼  HTTP (REST API)
FastAPI Backend (main.py / api.py)
    │
    ├── LangGraph Pipeline (pipeline.py)
    │     asr → relevance → normalize → chunk
    │     → topic → summarize → keywords → validate → structure
    │
    ├── ChromaDB Vector Store (rag.py)
    │     RAG retrieval + Mistral embeddings
    │
    └── DOCX Export (docx_export.py)
```

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/process-lecture` | POST | Upload audio/video, run pipeline, return notes |
| `/chat` | POST | Ask a question about a processed lecture |
| `/download-notes/{lecture_id}` | GET | Download notes as `.docx` |
| `/sessions` | GET | List active lecture sessions |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- A valid [Mistral AI API key](https://console.mistral.ai/)
- FFmpeg (for audio conversion via `pydub`)

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd Lecture-Assitant

# Install dependencies
pip install -r requirements.txt

# Create your .env file
cp .env.example .env
# Edit .env and add your MISTRAL_API_KEY
```

### Running

**Option 1 — Single command (recommended)**

```bash
streamlit run app.py
```

The app will:
1. Detect that the backend is not running
2. Launch `main.py` as a background process
3. Wait for the backend to become available
4. Open the Streamlit UI at `http://localhost:8501`

**Option 2 — Run separately**

```bash
# Terminal 1 — Start the backend
python main.py

# Terminal 2 — Start the frontend
streamlit run app.py
```

---

## 📖 Usage

1. **Upload** a lecture file (`.wav`, `.mp3`, `.mp4`, `.ogg`, `.m4a`)
2. Click **Generate Notes** — the pipeline transcribes and processes the lecture
3. **View** structured notes with topics, summaries, and keywords
4. Click **Download Notes** to export as a `.docx` file
5. Use the **Q&A Chat** to ask questions about the lecture content

---

## 🛠️ Tech Stack

- **Frontend**: Streamlit
- **Backend**: FastAPI + Uvicorn
- **AI Pipeline**: LangGraph + LangChain
- **LLM**: Mistral AI
- **Embeddings**: Mistral AI Embeddings
- **Vector Store**: ChromaDB
- **ASR**: faster-whisper
- **Export**: python-docx
