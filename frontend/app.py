import streamlit as st
import requests
import uuid
import hashlib
import os

# =========================================================
# CONFIG
# =========================================================

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="DocuMind AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown(
    """
    <style>

    .stApp {
        background: #0e1117;
    }

    .main-title {
        font-size: 42px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .subtitle {
        font-size: 17px;
        color: #9ca3af;
        margin-bottom: 30px;
    }

    .status-success {
        padding: 12px;
        border-radius: 10px;
        background: rgba(46, 160, 67, 0.15);
        border: 1px solid rgba(46, 160, 67, 0.4);
        color: #7ee787;
    }

    .document-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 10px;
        margin-bottom: 7px;
    }

    .source {
        background: #161b22;
        border-left: 3px solid #58a6ff;
        padding: 12px;
        margin-top: 8px;
        border-radius: 6px;
        font-size: 14px;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# SESSION STATE
# =========================================================

if "chat_id" not in st.session_state:

    st.session_state.chat_id = str(
        uuid.uuid4()
    )


if "messages" not in st.session_state:

    st.session_state.messages = []


if "documents" not in st.session_state:

    st.session_state.documents = []


if "processed_files" not in st.session_state:

    st.session_state.processed_files = set()


# =========================================================
# NEW CHAT FUNCTION
# =========================================================

def start_new_chat():

    old_chat_id = st.session_state.chat_id

    # Try deleting old Pinecone namespace
    try:

        requests.delete(
            f"{BACKEND_URL}/chat/{old_chat_id}",
            timeout=30
        )

    except Exception:
        pass

    # Create completely new chat
    st.session_state.chat_id = str(
        uuid.uuid4()
    )

    st.session_state.messages = []

    st.session_state.documents = []

    st.session_state.processed_files = set()

    st.rerun()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown(
        "## 📚 DocuMind AI"
    )

    st.caption(
        "AI-powered multi-document research assistant"
    )

    st.divider()

    # -----------------------------------------------------
    # NEW CHAT
    # -----------------------------------------------------

    if st.button(
        "🆕 New Chat",
        use_container_width=True
    ):

        start_new_chat()

    st.divider()

    # -----------------------------------------------------
    # DOCUMENT SECTION
    # -----------------------------------------------------

    st.markdown(
        "### 📄 Documents"
    )

    document_count = len(
        st.session_state.documents
    )

    st.markdown(
        f"""
        <div class="status-success">
        📚 <b>{document_count}</b>
        document{"s" if document_count != 1 else ""}
        in this chat
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")

    # -----------------------------------------------------
    # FILE UPLOADER
    # -----------------------------------------------------

    uploaded_files = st.file_uploader(
        "Upload PDF documents",
        type=["pdf"],
        accept_multiple_files=True,
        help="You can upload multiple PDFs and ask questions across them.",
    )

    # -----------------------------------------------------
    # SHOW SELECTED DOCUMENTS
    # -----------------------------------------------------

    if uploaded_files:

        st.markdown(
            "#### Selected documents"
        )

        for file in uploaded_files:

            st.markdown(
                f"""
                <div class="document-card">
                📄 {file.name}
                </div>
                """,
                unsafe_allow_html=True
            )

        # -------------------------------------------------
        # PROCESS BUTTON
        # -------------------------------------------------

        if st.button(
            "🚀 Process Documents",
            use_container_width=True
        ):

            total_new = 0

            progress = st.progress(
                0
            )

            new_files = []

            for file in uploaded_files:

                file_bytes = file.getvalue()

                file_hash = hashlib.md5(
                    file_bytes
                ).hexdigest()

                if file_hash not in st.session_state.processed_files:

                    new_files.append(
                        (
                            file,
                            file_hash,
                            file_bytes
                        )
                    )

            if not new_files:

                st.info(
                    "All selected documents are already processed."
                )

            else:

                for index, (
                    file,
                    file_hash,
                    file_bytes
                ) in enumerate(
                    new_files
                ):

                    with st.spinner(
                        f"Processing {file.name}..."
                    ):

                        try:

                            response = requests.post(

                                f"{BACKEND_URL}/upload",

                                files={
                                    "file": (
                                        file.name,
                                        file_bytes,
                                        "application/pdf"
                                    )
                                },

                                data={
                                    "chat_id":
                                        st.session_state.chat_id
                                },

                                timeout=180
                            )

                            if response.status_code == 200:

                                data = response.json()

                                st.session_state.documents.append(
                                    {
                                        "name":
                                            file.name,

                                        "chunks":
                                            data.get(
                                                "chunks_created",
                                                0
                                            )
                                    }
                                )

                                st.session_state.processed_files.add(
                                    file_hash
                                )

                                total_new += 1

                                st.success(
                                    f"✅ {file.name} processed"
                                )

                            else:

                                st.error(
                                    f"❌ {file.name}: "
                                    f"{response.text}"
                                )

                        except requests.exceptions.ConnectionError:

                            st.error(
                                "❌ Cannot connect to backend. "
                                "Make sure FastAPI is running "
                                "on port 8000."
                            )

                        except Exception as e:

                            st.error(
                                f"❌ Error processing "
                                f"{file.name}: {str(e)}"
                            )

                    progress.progress(
                        (index + 1) /
                        len(new_files)
                    )

                if total_new > 0:

                    st.success(
                        f"🎉 {total_new} new document"
                        f"{'s' if total_new != 1 else ''} "
                        "added to this chat!"
                    )

                st.rerun()

    # -----------------------------------------------------
    # CURRENT DOCUMENTS
    # -----------------------------------------------------

    if st.session_state.documents:

        st.divider()

        st.markdown(
            "#### 📚 Documents in this chat"
        )

        for i, document in enumerate(
            st.session_state.documents,
            start=1
        ):

            st.markdown(
                f"""
                <div class="document-card">
                <b>{i}.</b> 📄 {document["name"]}
                </div>
                """,
                unsafe_allow_html=True
            )

    # -----------------------------------------------------
    # STATUS
    # -----------------------------------------------------

    st.divider()

    if st.session_state.documents:

        st.markdown(
            """
            <div class="status-success">
            🟢 Documents ready for questions
            </div>
            """,
            unsafe_allow_html=True
        )

    else:

        st.caption(
            "Upload and process PDFs to start chatting."
        )

    # -----------------------------------------------------
    # CLEAR CHAT HISTORY ONLY
    # -----------------------------------------------------

    st.divider()

    if st.button(
        "🗑️ Clear Chat History",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()


# =========================================================
# MAIN HEADER
# =========================================================

st.markdown(
    '<div class="main-title">📚 DocuMind AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Upload multiple documents and ask questions using '
    'AI-powered semantic search.'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# EMPTY STATE
# =========================================================

if not st.session_state.documents:

    st.markdown(
        """
        <div style="
            background:#161b22;
            border:1px solid #30363d;
            border-radius:14px;
            padding:25px;
            margin-bottom:20px;
        ">

        <h3>👋 Welcome to DocuMind AI</h3>

        <p>
        Upload one or multiple PDF documents from the sidebar.
        </p>

        <p>
        You can then ask questions about individual documents
        or compare information across multiple documents.
        </p>

        <p>
        Use <b>🆕 New Chat</b> whenever you want to start
        a completely separate document session.
        </p>

        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# CHAT HISTORY
# =========================================================

for message in st.session_state.messages:

    with st.chat_message(
        message["role"]
    ):

        st.markdown(
            message["content"]
        )

        if (
            message["role"] == "assistant"
            and message.get("sources")
        ):

            with st.expander(
                "📚 Sources"
            ):

                shown_sources = set()

                for source in message["sources"]:

                    filename = source.get(
                        "filename",
                        "Unknown"
                    )

                    score = source.get(
                        "score",
                        0
                    )

                    source_key = (
                        filename,
                        round(score, 4)
                    )

                    if source_key in shown_sources:
                        continue

                    shown_sources.add(
                        source_key
                    )

                    st.markdown(
                        f"""
                        <div class="source">
                        📄 <b>{filename}</b><br>
                        Relevance score:
                        {score:.4f}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )


# =========================================================
# CHAT INPUT
# =========================================================

question = st.chat_input(
    "Ask something about your documents..."
)


# =========================================================
# HANDLE QUESTION
# =========================================================

if question:

    # -----------------------------------------------------
    # Check documents
    # -----------------------------------------------------

    if not st.session_state.documents:

        st.warning(
            "Please upload and process at least one PDF first."
        )

        st.stop()

    # -----------------------------------------------------
    # Add user message
    # -----------------------------------------------------

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message(
        "user"
    ):

        st.markdown(
            question
        )

    # -----------------------------------------------------
    # Ask backend
    # -----------------------------------------------------

    with st.chat_message(
        "assistant"
    ):

        with st.spinner(
            "🔎 Searching your documents..."
        ):

            try:

                response = requests.post(

                    f"{BACKEND_URL}/ask",

                    json={
                        "question":
                            question,

                        "chat_id":
                            st.session_state.chat_id
                    },

                    timeout=180
                )

                if response.status_code == 200:

                    data = response.json()

                    answer = data.get(
                        "answer",
                        "No answer returned."
                    )

                    sources = data.get(
                        "sources",
                        []
                    )

                    st.markdown(
                        answer
                    )

                    # -------------------------------------------------
                    # Sources
                    # -------------------------------------------------

                    if sources:

                        with st.expander(
                            "📚 Sources"
                        ):

                            shown_files = set()

                            for source in sources:

                                filename = source.get(
                                    "filename",
                                    "Unknown"
                                )

                                score = source.get(
                                    "score",
                                    0
                                )

                                if filename in shown_files:
                                    continue

                                shown_files.add(
                                    filename
                                )

                                st.markdown(
                                    f"""
                                    <div class="source">
                                    📄 <b>{filename}</b><br>
                                    Relevance score:
                                    {score:.4f}
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )

                    # -------------------------------------------------
                    # Save assistant response
                    # -------------------------------------------------

                    st.session_state.messages.append(
                        {
                            "role":
                                "assistant",

                            "content":
                                answer,

                            "sources":
                                sources
                        }
                    )

                else:

                    error_message = (
                        f"Backend error: "
                        f"{response.text}"
                    )

                    st.error(
                        error_message
                    )

                    st.session_state.messages.append(
                        {
                            "role":
                                "assistant",

                            "content":
                                error_message,

                            "sources":
                                []
                        }
                    )

            except requests.exceptions.ConnectionError:

                error_message = (
                    "❌ Cannot connect to the "
                    "DocuMind backend. "
                    "Make sure FastAPI is running "
                    "on port 8000."
                )

                st.error(
                    error_message
                )

                st.session_state.messages.append(
                    {
                        "role":
                            "assistant",

                        "content":
                            error_message,

                        "sources":
                            []
                    }
                )

            except Exception as e:

                error_message = (
                    f"❌ Error: {str(e)}"
                )

                st.error(
                    error_message
                )

                st.session_state.messages.append(
                    {
                        "role":
                            "assistant",

                        "content":
                            error_message,

                        "sources":
                            []
                    }
                )