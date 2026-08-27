from pathlib import Path
import shutil

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Form
)

from pydantic import BaseModel

from langchain_groq import ChatGroq

from backend.config import GROQ_API_KEY

from backend.rag import (
    process_document,
    search_documents,
    delete_chat_namespace
)


# =========================================================
# FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title="DocuMind AI",

    description=(
        "AI-powered document research "
        "and question answering system"
    ),

    version="2.0.0"
)


# =========================================================
# UPLOAD DIRECTORY
# =========================================================

UPLOAD_DIR = Path("uploads")

UPLOAD_DIR.mkdir(
    exist_ok=True
)


# =========================================================
# QUESTION MODEL
# =========================================================

class QuestionRequest(BaseModel):

    question: str

    chat_id: str


# =========================================================
# HOME
# =========================================================

@app.get("/")
def home():

    return {
        "message": "DocuMind AI API is running!",
        "status": "success"
    }


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# =========================================================
# PDF UPLOAD
# =========================================================

@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    chat_id: str = Form(...)
):

    # -----------------------------------------------------
    # Validate chat ID
    # -----------------------------------------------------

    if not chat_id.strip():

        raise HTTPException(
            status_code=400,
            detail="Chat ID is required."
        )

    # -----------------------------------------------------
    # Validate PDF
    # -----------------------------------------------------

    if not file.filename.lower().endswith(
        ".pdf"
    ):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    # -----------------------------------------------------
    # Save file
    # -----------------------------------------------------

    file_path = (
        UPLOAD_DIR /
        file.filename
    )

    with open(
        file_path,
        "wb"
    ) as buffer:

        shutil.copyfileobj(
            file.file,
            buffer
        )

    try:

        # -------------------------------------------------
        # Process document inside current chat namespace
        # -------------------------------------------------

        result = process_document(
            str(file_path),
            file.filename,
            chat_id
        )

        return {

            "filename":
                file.filename,

            "characters_extracted":
                result["characters"],

            "chunks_created":
                result["chunks"],

            "message":
                "PDF processed successfully."
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =========================================================
# ASK QUESTION
# =========================================================

@app.post("/ask")
async def ask_question(
    request: QuestionRequest
):

    try:

        # -------------------------------------------------
        # Search ONLY current chat's documents
        # -------------------------------------------------

        documents = search_documents(
            request.question,
            namespace=request.chat_id,
            top_k=8
        )

        if not documents:

            return {

                "answer":
                    "I couldn't find relevant information "
                    "in the documents uploaded in this chat.",

                "sources": []
            }

        # -------------------------------------------------
        # Build context
        # -------------------------------------------------

        context_parts = []

        for i, doc in enumerate(
            documents,
            start=1
        ):

            context_parts.append(
                f"""
DOCUMENT {i}
FILE: {doc['filename']}

{doc['text']}
"""
            )

        context = "\n\n".join(
            context_parts
        )

        # -------------------------------------------------
        # Initialize Groq
        # -------------------------------------------------

        llm = ChatGroq(

            model="openai/gpt-oss-120b",

            temperature=0,

            groq_api_key=GROQ_API_KEY
        )

        # -------------------------------------------------
        # RAG PROMPT
        # -------------------------------------------------

        prompt = f"""
You are DocuMind AI, an intelligent
multi-document research assistant.

The user may have uploaded multiple documents
in the current chat.

Answer the user's question using ONLY
the information provided in the document
context below.

IMPORTANT RULES:

1. Use only the provided document context.
2. Do not invent information.
3. If the question relates to one specific
   document, answer from that document.
4. If the question requires information from
   multiple documents, combine the relevant
   information from those documents.
5. Always make it clear which document the
   information comes from when useful.
6. If the answer cannot be found in the
   uploaded documents, say so clearly.
7. Do not use information from previous chats.
8. Do not assume documents that are not shown
   in the current context.

DOCUMENT CONTEXT:

{context}

USER QUESTION:

{request.question}

Provide a clear, accurate and concise answer.
"""

        # -------------------------------------------------
        # Generate answer
        # -------------------------------------------------

        response = llm.invoke(
            prompt
        )

        # -------------------------------------------------
        # Return response
        # -------------------------------------------------

        return {

            "answer":
                response.content,

            "sources":
                [
                    {
                        "filename":
                            doc["filename"],

                        "score":
                            doc["score"]
                    }

                    for doc in documents
                ]
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =========================================================
# NEW CHAT
# =========================================================

@app.delete("/chat/{chat_id}")
def delete_chat(
    chat_id: str
):

    try:

        success = delete_chat_namespace(
            chat_id
        )

        return {
            "success": success,
            "message": "Chat documents deleted."
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )