import os
import json
import time
from pypdf import PdfReader
from typing import List, Dict, Any, Tuple
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from backend.app.config import settings
from backend.app.utils.logger import logger
from backend.app.utils.book_generator import generate_mock_textbooks

# Global dictionary to hold FAISS stores for each role
_vector_stores: Dict[str, FAISS] = {}
_embeddings = None

def get_embeddings_model():
    """
    Singleton pattern to load HuggingFace Embeddings.
    """
    global _embeddings
    if _embeddings is None:
        logger.info("Initializing HuggingFace Embeddings (all-MiniLM-L6-v2)...")
        # Initialize with CPU device target to avoid CUDA dependency issues
        _embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"}
        )
        logger.info("HuggingFace Embeddings model loaded.")
    return _embeddings

def _scan_knowledge_base(role_dir: str) -> List[Dict[str, Any]]:
    """
    Scans the role directory for PDF files and returns their metadata (name, mtime).
    """
    pdf_files = []
    if not os.path.exists(role_dir):
        return pdf_files
    for filename in os.listdir(role_dir):
        if filename.endswith(".pdf"):
            path = os.path.join(role_dir, filename)
            pdf_files.append({
                "filename": filename,
                "path": path,
                "mtime": os.path.getmtime(path)
            })
    return pdf_files

def _load_and_chunk_pdf(filepath: str, role: str) -> List[Document]:
    """
    Extracts text page-by-page from PDF and returns LangChain Documents with metadata.
    """
    documents = []
    book_name = os.path.basename(filepath)
    try:
        reader = PdfReader(filepath)
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )
        
        current_chapter = "Unknown"
        for page_num in range(len(reader.pages)):
            page = reader.pages[page_num]
            page_text = page.extract_text()
            if not page_text or not page_text.strip():
                continue
                
            # Simple heuristic to extract chapter heading
            lines = page_text.split("\n")
            for line in lines[:3]:  # Check first few lines of page
                line_clean = line.strip()
                if line_clean:
                    if "chapter" in line_clean.lower() or "introduction" in line_clean.lower():
                        current_chapter = line_clean
                        break
                        
            chunks = text_splitter.split_text(page_text)
            for chunk_idx, chunk in enumerate(chunks):
                doc_metadata = {
                    "book_name": book_name,
                    "chapter": current_chapter,
                    "page_number": page_num + 1,
                    "role": role,
                    "chunk_id": f"{book_name}_p{page_num+1}_c{chunk_idx}"
                }
                documents.append(Document(page_content=chunk, metadata=doc_metadata))
                
    except Exception as e:
        logger.error(f"Error parsing PDF file {filepath} using pypdf for chunking: {e}")
    return documents

def initialize_rag(kb_dir: str = None, vs_dir: str = None):
    """
    Startup initialization of RAG pipeline:
    1. Generates mock books if missing.
    2. Builds or reloads FAISS vector DB for each role.
    """
    global _vector_stores
    
    kb_dir = kb_dir or settings.knowledge_base_dir
    vs_dir = vs_dir or settings.vector_store_dir
    
    # 1. Generate books if missing
    generate_mock_textbooks(kb_dir)
    
    os.makedirs(vs_dir, exist_ok=True)
    embeddings = get_embeddings_model()
    
    roles = ["ai_ml", "data_science", "backend", "full_stack"]
    for role in roles:
        role_kb_path = os.path.join(kb_dir, role)
        role_vs_path = os.path.join(vs_dir, role)
        os.makedirs(role_kb_path, exist_ok=True)
        
        current_books = _scan_knowledge_base(role_kb_path)
        
        # Load registry
        registry_path = os.path.join(role_vs_path, "registry.json")
        needs_rebuild = False
        
        if not os.path.exists(registry_path) or not os.path.exists(os.path.join(role_vs_path, "index.faiss")):
            needs_rebuild = True
        else:
            try:
                with open(registry_path, "r") as f:
                    registry = json.load(f)
                # Check if file count or modification times differ
                registered_books = {b["filename"]: b["mtime"] for b in registry}
                if len(current_books) != len(registry):
                    needs_rebuild = True
                else:
                    for cb in current_books:
                        if cb["filename"] not in registered_books or abs(cb["mtime"] - registered_books[cb["filename"]]) > 1:
                            needs_rebuild = True
                            break
            except Exception as e:
                logger.error(f"Error reading vector registry for {role}, rebuilding: {e}")
                needs_rebuild = True
                
        if needs_rebuild:
            logger.info(f"Rebuilding vector database for role: '{role}'...")
            documents = []
            for book in current_books:
                book_docs = _load_and_chunk_pdf(book["path"], role)
                documents.extend(book_docs)
                
            if documents:
                # Build FAISS index
                vector_store = FAISS.from_documents(documents, embeddings)
                os.makedirs(role_vs_path, exist_ok=True)
                vector_store.save_local(role_vs_path)
                
                # Write registry
                registry = [{"filename": b["filename"], "mtime": b["mtime"]} for b in current_books]
                with open(registry_path, "w") as f:
                    json.dump(registry, f, indent=2)
                    
                _vector_stores[role] = vector_store
                logger.info(f"FAISS index built and saved for '{role}' with {len(documents)} chunks.")
            else:
                logger.warning(f"No textbook documents found for role '{role}'. Vector database empty.")
        else:
            logger.info(f"Loading existing FAISS index for role: '{role}'...")
            try:
                _vector_stores[role] = FAISS.load_local(
                    role_vs_path,
                    embeddings,
                    allow_dangerous_deserialization=True  # Required for loading local FAISS pickle
                )
                logger.info(f"Successfully loaded FAISS index for '{role}'.")
            except Exception as e:
                logger.error(f"Failed to load FAISS index for '{role}': {e}. Rebuilding...")
                # Fallback to rebuild
                documents = []
                for book in current_books:
                    book_docs = _load_and_chunk_pdf(book["path"], role)
                    documents.extend(book_docs)
                if documents:
                    vector_store = FAISS.from_documents(documents, embeddings)
                    vector_store.save_local(role_vs_path)
                    _vector_stores[role] = vector_store

def retrieve_context(role: str, query: str, k: int = 5) -> List[Dict[str, Any]]:
    """
    Performs similarity search on the role-specific vector store.
    Returns list of dictionaries containing text and source metadata.
    """
    global _vector_stores
    
    if role not in _vector_stores:
        # Try loading/initializing if missing
        vs_dir = os.path.join(settings.vector_store_dir, role)
        if os.path.exists(os.path.join(vs_dir, "index.faiss")):
            try:
                embeddings = get_embeddings_model()
                _vector_stores[role] = FAISS.load_local(
                    vs_dir,
                    embeddings,
                    allow_dangerous_deserialization=True
                )
            except Exception as e:
                logger.error(f"Error lazy-loading vector store for {role}: {e}")
                return []
        else:
            logger.warning(f"No vector store available for role: {role}")
            return []
            
    vector_store = _vector_stores[role]
    try:
        # Search with similarity scores
        results_with_scores = vector_store.similarity_search_with_relevance_scores(query, k=k)
        retrieved_items = []
        for doc, score in results_with_scores:
            retrieved_items.append({
                "content": doc.page_content,
                "book_name": doc.metadata.get("book_name", "Unknown"),
                "chapter": doc.metadata.get("chapter", "Unknown"),
                "page_number": doc.metadata.get("page_number", 0),
                "similarity_score": float(score)
            })
        return retrieved_items
    except Exception as e:
        logger.error(f"Error performing similarity search: {e}")
        return []
