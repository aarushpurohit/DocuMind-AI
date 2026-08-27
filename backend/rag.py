from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from pinecone import Pinecone, ServerlessSpec

from backend.config import (
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
)


# =========================================================
# EMBEDDING MODEL
# =========================================================

embedding_model = None


def get_embedding_model():

    global embedding_model

    if embedding_model is None:

        # Import only when actually needed.
        # This prevents PyTorch/SentenceTransformer
        # from loading during FastAPI startup.
        from sentence_transformers import SentenceTransformer

        embedding_model = SentenceTransformer(
            "all-MiniLM-L6-v2",
            device="cpu"
        )

    return embedding_model


# =========================================================
# PDF TEXT EXTRACTION
# =========================================================

def extract_text_from_pdf(file_path: str) -> str:

    reader = PdfReader(file_path)

    text = []

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text.append(page_text)

    return "\n".join(text)


# =========================================================
# TEXT CHUNKING
# =========================================================

def create_chunks(text: str):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150
    )

    return splitter.split_text(text)


# =========================================================
# PINECONE CONNECTION
# =========================================================

def get_pinecone_index():

    pc = Pinecone(
        api_key=PINECONE_API_KEY
    )

    existing_indexes = [
        index.name
        for index in pc.list_indexes()
    ]

    if PINECONE_INDEX_NAME not in existing_indexes:

        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            ),
        )

    return pc.Index(
        PINECONE_INDEX_NAME
    )


# =========================================================
# PROCESS DOCUMENT
# =========================================================

def process_document(
    file_path: str,
    filename: str,
    namespace: str
):

    # -----------------------------------------------------
    # Extract text
    # -----------------------------------------------------

    text = extract_text_from_pdf(
        file_path
    )

    if not text.strip():

        raise ValueError(
            "No readable text found in the PDF."
        )

    # -----------------------------------------------------
    # Create chunks
    # -----------------------------------------------------

    chunks = create_chunks(
        text
    )

    if not chunks:

        raise ValueError(
            "Could not create text chunks from the PDF."
        )

    # -----------------------------------------------------
    # Load embedding model only when required
    # -----------------------------------------------------

    model = get_embedding_model()

    # -----------------------------------------------------
    # Generate embeddings
    # -----------------------------------------------------

    embeddings = model.encode(
        chunks,
        batch_size=16,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True
    ).tolist()

    # -----------------------------------------------------
    # Connect to Pinecone
    # -----------------------------------------------------

    index = get_pinecone_index()

    # -----------------------------------------------------
    # Prepare vectors
    # -----------------------------------------------------

    vectors = []

    for i, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):

        vectors.append(
            {
                "id": f"{filename}-{i}",
                "values": embedding,
                "metadata": {
                    "filename": filename,
                    "text": chunk
                }
            }
        )

    # -----------------------------------------------------
    # Upload vectors
    # -----------------------------------------------------

    index.upsert(
        vectors=vectors,
        namespace=namespace
    )

    return {
        "characters": len(text),
        "chunks": len(chunks),
        "filename": filename
    }


# =========================================================
# SEARCH DOCUMENTS
# =========================================================

def search_documents(
    query: str,
    namespace: str,
    top_k: int = 8
):

    # -----------------------------------------------------
    # Load embedding model only when required
    # -----------------------------------------------------

    model = get_embedding_model()

    # -----------------------------------------------------
    # Create query embedding
    # -----------------------------------------------------

    query_embedding = model.encode(
        query,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True
    ).tolist()

    # -----------------------------------------------------
    # Connect to Pinecone
    # -----------------------------------------------------

    index = get_pinecone_index()

    # -----------------------------------------------------
    # Search current chat namespace
    # -----------------------------------------------------

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        namespace=namespace
    )

    documents = []

    for match in results.matches:

        metadata = match.metadata or {}

        documents.append(
            {
                "text": metadata.get(
                    "text",
                    ""
                ),

                "filename": metadata.get(
                    "filename",
                    ""
                ),

                "score": float(
                    match.score
                )
            }
        )

    return documents


# =========================================================
# DELETE CHAT NAMESPACE
# =========================================================

def delete_chat_namespace(
    namespace: str
):

    index = get_pinecone_index()

    try:

        index.delete(
            delete_all=True,
            namespace=namespace
        )

        return True

    except Exception:

        return False