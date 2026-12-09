"""
Vector store for SupportPilot policy documents.

- Loads Markdown policy files from data/policies
- Splits them by headings so each chunk is one topic
- Embeds chunks with OpenAI and stores them in ChromaDB
- Provides search_policies() for the knowledge search tool

Run:  python -m rag.vector_store          (build if empty + test search)
      python -m rag.vector_store --reset  (rebuild from scratch)
"""

import glob
import logging
import os
import sys

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from config.settings import CHROMA_DIR, EMBEDDING_MODEL, OPENAI_API_KEY, POLICY_DIR

logger = logging.getLogger(__name__)

COLLECTION_NAME = "supportpilot_policies"

# Split at these Markdown headings and keep them as metadata
HEADERS_TO_SPLIT_ON = [("#", "document"), ("##", "section")]


def _get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=OPENAI_API_KEY)


def load_policy_chunks() -> list[Document]:
    """Read every .md file in POLICY_DIR and split it into topic-sized chunks."""
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=HEADERS_TO_SPLIT_ON, strip_headers=False
    )

    # long text will be split
    size_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)

    chunks: list[Document] = []
    files = sorted(glob.glob(os.path.join(POLICY_DIR, "*.md")))

    if not files:
        raise FileNotFoundError(f"No policy files found in {POLICY_DIR}")

    for path in files:
        source = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            text = f.read()

        for doc in size_splitter.split_documents(header_splitter.split_text(text)):
            doc.metadata["source"] = source
            doc.metadata.setdefault("section", doc.metadata.get("document", "General"))
            chunks.append(doc)

    logger.info("Loaded %d chunks from %d policy files", len(chunks), len(files))
    return chunks


def get_vector_store(reset: bool = False) -> Chroma:
    """Return the Chroma store, building it from the policy files if needed."""
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=_get_embeddings(),
        persist_directory=CHROMA_DIR,
    )

    if reset:
        store.delete_collection()
        store = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=_get_embeddings(),
            persist_directory=CHROMA_DIR,
        )

    if store._collection.count() == 0:
        chunks = load_policy_chunks()
        store.add_documents(chunks)
        logger.info("Indexed %d chunks into ChromaDB", len(chunks))

    return store


def search_policies(query: str, k: int = 3) -> list[dict]:
    """Return the k most relevant policy chunks for a question."""
    store = get_vector_store()
    results = store.similarity_search_with_relevance_scores(query, k=k)
    return [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source", "unknown"),
            "section": doc.metadata.get("section", "General"),
            "score": round(score, 3),
        }
        for doc, score in results
    ]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    store = get_vector_store(reset="--reset" in sys.argv)
    print(f"Chunks in ChromaDB: {store._collection.count()}\n")

    for question in ["Can I return socks?", "How long does a UPI refund take?"]:
        print(f"Q: {question}")
        for hit in search_policies(question, k=2):
            print(f"  -> {hit['source']} | {hit['section']} | score {hit['score']}")
        print()
