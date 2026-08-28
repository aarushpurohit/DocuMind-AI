# DocuMind AI — Multi-Document AI Research Assistant

A Retrieval-Augmented Generation (RAG) application that allows users to upload multiple PDF documents and ask natural-language questions about their content. The application extracts document text, creates semantic embeddings, stores them in Pinecone, retrieves relevant context, and generates grounded answers using a Groq-hosted LLM.

**Live Demo:** https://modest-upliftment-production-be47.up.railway.app

---

## ✨ Features

- **📄 Multi-PDF Upload** — Upload and process multiple PDF documents.
- **🧠 RAG-Powered Question Answering** — Ask natural-language questions about uploaded documents.
- **🔎 Semantic Search** — Retrieve relevant document chunks using vector similarity search.
- **🗂️ Chat-Based Document Isolation** — Keep documents separated by chat session.
- **📚 Multi-Document Retrieval** — Search across multiple uploaded documents.
- **📌 Source Attribution** — Display source document information with responses.
- **⚡ FastAPI Backend** — REST API for document processing and question answering.
- **🖥️ Streamlit Frontend** — Interactive document upload and chat interface.
- **☁️ Railway Deployment** — Deployed frontend and backend services.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | Streamlit |
| LLM | Groq |
| RAG | LangChain |
| Embeddings | Sentence Transformers |
| Vector Database | Pinecone |
| PDF Processing | pypdf |
| Deployment | Railway |

---

## 📁 Project Structure

```text
DocuMind-AI/
├── backend/
├── frontend/
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.13+
- Groq API Key
- Pinecone API Key

### Installation

1. **Clone the repository**

```bash
git clone https://github.com/aarushpurohit/DocuMind-AI.git
cd DocuMind-AI
```

2. **Create a virtual environment**

```bash
python -m venv .venv
```

**Windows:**

```bash
.venv\Scripts\activate
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
pip install -r frontend/requirements.txt
```

4. **Configure environment variables**

Create a `.env` file and add:

```env
GROQ_API_KEY=your_groq_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=your_pinecone_index
```

5. **Run the backend**

```bash
uvicorn backend.main:app --reload
```

6. **Run the frontend**

Open another terminal:

```bash
cd frontend
streamlit run app.py
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API status |
| `GET` | `/health` | Health check |
| `POST` | `/upload` | Upload and process a PDF |
| `POST` | `/ask` | Ask a question about uploaded documents |
| `DELETE` | `/chat/{chat_id}` | Delete a chat |

### API Documentation

**Swagger UI:**  
https://documind-ai-production-5515.up.railway.app/docs

---

## 🔧 How It Works

```text
PDF Upload
    │
    ▼
Text Extraction
    │
    ▼
Text Chunking
    │
    ▼
Sentence Transformers
    │
    ▼
Pinecone Vector Database
    │
    ▼
Semantic Similarity Search
    │
    ▼
Relevant Document Context
    │
    ▼
Groq LLM
    │
    ▼
Grounded Answer + Sources
```

1. **Upload** — Users upload one or more PDF documents.
2. **Extract** — Text is extracted from the PDFs.
3. **Chunk** — Documents are divided into smaller searchable chunks.
4. **Embed** — Chunks are converted into semantic embeddings.
5. **Store** — Embeddings and metadata are stored in Pinecone.
6. **Retrieve** — User questions are matched against relevant document chunks.
7. **Generate** — Retrieved context is provided to the Groq LLM.
8. **Respond** — The application returns a grounded answer with source information.

---

## ☁️ Deployment

DocuMind AI is deployed on Railway.

**Frontend:**  
https://modest-upliftment-production-be47.up.railway.app

**Backend:**  
https://documind-ai-production-5515.up.railway.app

---

> Built with Python, FastAPI, Streamlit, LangChain, Sentence Transformers, Pinecone, and Groq.
