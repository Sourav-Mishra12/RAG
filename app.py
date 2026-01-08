# app.py

import streamlit as st
import tempfile
import os

from app_core.settings import PROJECT_NAME
from app_core.name_utils import to_collection_name
from app_core.department_detector import detect_department

from document_ingestion.pdf_loader import PDFTextLoader
from document_ingestion.text_chunker import TextChunker
from document_ingestion.embedder_generator import EmbeddingGenerator

from vector_db.collection_manager import recreate_collection
from vector_db.vector_upsert import upsert_vectors

from rag_pipeline.context_retrieval import ContextRetriever
from rag_pipeline.answer_generator import AnswerGenerator

# -------------------------------------------------
# Page config
# -------------------------------------------------
st.set_page_config(
    page_title=PROJECT_NAME,
    page_icon="📘",
    layout="centered",
)

# -------------------------------------------------
# Dark mode toggle
# -------------------------------------------------
dark_mode = st.toggle("🌙 Dark mode")

if dark_mode:
    st.markdown(
        """
        <style>
        body, .main {
            background-color:#0f172a;
            color:#e5e7eb;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# -------------------------------------------------
# Header
# -------------------------------------------------
st.title("📘 AI Document Assistant")
st.caption(
    "Multi-PDF • Dynamic departments • Auto-detection • No hallucinations"
)

# -------------------------------------------------
# Sidebar
# -------------------------------------------------
with st.sidebar:
    st.markdown("### 🏢 Department")

    department_input = st.text_input(
        "Department name (optional)",
        placeholder="Leave empty to auto-detect",
    )

    uploaded_files = st.file_uploader(
        "Upload PDF documents",
        type=["pdf"],
        accept_multiple_files=True,
    )

    ingest_clicked = st.button("📥 Ingest documents")

# -------------------------------------------------
# Guard: no PDFs uploaded
# -------------------------------------------------
if not uploaded_files:
    st.info("👈 Upload one or more PDF documents to get started")
    st.stop()

# -------------------------------------------------
# Ingestion logic (WITH AUTO-DETECTION)
# -------------------------------------------------
if ingest_clicked:
    with st.spinner("Processing documents..."):
        all_texts = []

        for file in uploaded_files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(file.read())
                tmp_path = tmp.name

            text = PDFTextLoader(tmp_path).load_text()
            all_texts.append(text)

            os.unlink(tmp_path)

        combined_text = "\n".join(all_texts)

        # 🔥 AUTO-DETECT DEPARTMENT (only if user didn't specify)
        if department_input.strip():
            final_department = department_input.strip()
            st.info(f"📌 Using user-defined department: **{final_department}**")
        else:
            final_department = detect_department(combined_text)
            st.info(f"📌 Auto-detected department: **{final_department}**")

        collection_name = to_collection_name(final_department)

        chunks = TextChunker().split_text(combined_text)
        embeddings = EmbeddingGenerator().generate(chunks)

        recreate_collection(collection_name)
        upsert_vectors(embeddings, chunks, collection_name)

        st.success(
            f"Documents ingested under **{final_department}** department!"
        )

# -------------------------------------------------
# Question answering
# -------------------------------------------------
st.markdown("---")
query = st.text_input(
    "Ask a question",
    placeholder="Notice period kitne din ka hota hai?",
)

if query:
    retriever = ContextRetriever(collection_name)
    answerer = AnswerGenerator()

    contexts = retriever.retrieve(query)
    answer = answerer.generate(query, contexts)

    st.subheader("Answer")
    st.success(answer)

    with st.expander("View supporting context"):
        for ctx in contexts:
            st.write(ctx)
