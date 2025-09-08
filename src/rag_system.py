import os
import logging
import shutil
import time
from typing import List, Optional
from pathlib import Path

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, DirectoryLoader, PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain.schema import Document
from langchain_huggingface import HuggingFaceEmbeddings

from config.settings import settings

logger = logging.getLogger(__name__)


class RAGSystem:
    """RAG system for personal portfolio/resume knowledge"""
    
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self.vectorstore = None
        # Rebuild fresh on startup to avoid stale data from previous runs
        self._initialize_vectorstore(force_reload=True)
    
    def _initialize_vectorstore(self, force_reload=False):
        """Initialize or load the vector store"""
        try:
            # If force_reload or no existing vectorstore, create new one
            if force_reload or not os.path.exists(settings.vector_db_path):
                if force_reload:
                    self._clear_persist_dir()
                # Create new vectorstore from data
                self._create_vectorstore()
            else:
                # Try to load existing vectorstore
                self.vectorstore = Chroma(
                    persist_directory=settings.vector_db_path,
                    embedding_function=self.embeddings
                )
                logger.info("Loaded existing vector store")
                
                # Check if it has any real content (not just placeholder)
                try:
                    sources = self.get_sources()
                    if sources == ["placeholder"]:
                        logger.warning("Existing vector store only contains placeholder data, recreating...")
                        self._create_vectorstore()
                except Exception as e:
                    logger.warning(f"Error checking existing vector store content: {e}, recreating...")
                    self._create_vectorstore()
        except Exception as e:
            logger.error(f"Error initializing vectorstore: {e}")
            # Fallback to empty vectorstore
            self._create_empty_vectorstore()
    
    def force_reload(self):
        """Force reload documents into the vector store"""
        logger.info("Force reloading documents...")
        self._initialize_vectorstore(force_reload=True)

    def _clear_persist_dir(self):
        """Remove the Chroma persistence directory safely (handles Windows locks)."""
        try:
            # Drop reference to current vectorstore to release file handles
            self.vectorstore = None
            persist_dir = Path(settings.vector_db_path)
            if not persist_dir.exists():
                return
            retries = 5
            for attempt in range(1, retries + 1):
                try:
                    shutil.rmtree(persist_dir)
                    logger.info(f"Cleared vector DB directory: {persist_dir}")
                    break
                except Exception as e:
                    if attempt == retries:
                        logger.warning(f"Failed to clear vector DB directory after {retries} attempts: {e}")
                        raise
                    # Wait briefly and retry (handles transient Windows file locks)
                    time.sleep(0.5 * attempt)
        except Exception as e:
            logger.warning(f"Error clearing persistence directory: {e}")
    
    def _create_vectorstore(self):
        """Create vectorstore from documents"""
        logger.info("Creating new vectorstore from documents")
        
        # Load documents
        documents = self._load_documents()
        
        if not documents:
            logger.warning("No documents found, creating empty vectorstore")
            self._create_empty_vectorstore()
            return
        
        # Split documents into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Create vectorstore
        self.vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=self.embeddings,
            persist_directory=settings.vector_db_path
        )
        
        # Persist the vectorstore
        self.vectorstore.persist()
        logger.info(f"Created vectorstore with {len(chunks)} chunks")
    
    def _create_empty_vectorstore(self):
        """Create empty vectorstore"""
        # Create a dummy document to initialize the vectorstore
        dummy_doc = Document(
            page_content="This is a placeholder document for the portfolio knowledge base.",
            metadata={"source": "placeholder"}
        )
        
        self.vectorstore = Chroma.from_documents(
            documents=[dummy_doc],
            embedding=self.embeddings,
            persist_directory=settings.vector_db_path
        )
        self.vectorstore.persist()
        logger.info("Created empty vectorstore")
    
    def _load_documents(self) -> List[Document]:
        """Load documents from the data directory"""
        documents = []
        # Try different possible paths for the data directory - prioritize parent directory
        possible_paths = [
            Path(__file__).parent.parent / "data",  # Project root data directory (most likely)
            Path("../data"),                        # Relative to src directory
            Path("./data"),                         # Current working directory data
        ]
        
        # Debug logging
        current_dir = Path.cwd()
        logger.info(f"Current working directory: {current_dir}")
        logger.info(f"Script file location: {Path(__file__).parent}")
        
        data_path = None
        for path in possible_paths:
            abs_path = path.absolute()
            exists = path.exists()
            logger.info(f"Checking path: {abs_path} - exists: {exists}")
            if exists:
                # Look for supported files
                md_files = list(path.glob("**/*.md"))
                txt_files = list(path.glob("**/*.txt"))
                pdf_files = list(path.glob("**/*.pdf"))
                logger.info(f"  Found files -> md: {len(md_files)}, txt: {len(txt_files)}, pdf: {len(pdf_files)}")
                if md_files or txt_files or pdf_files:
                    data_path = path
                    logger.info(f"Using data directory at: {abs_path}")
                    break

        if not data_path:
            logger.warning("No supported files (.md/.txt/.pdf) found in any expected data paths")
            logger.warning(f"Checked paths: {[str(p.absolute()) for p in possible_paths]}")
            return documents
        
        # Load text files
        try:
            loader = DirectoryLoader(
                str(data_path),
                glob="**/*.txt",
                loader_cls=TextLoader,
                loader_kwargs={"encoding": "utf-8"}
            )
            txt_docs = loader.load()
            logger.info(f"Loaded {len(txt_docs)} text documents")
            documents.extend(txt_docs)
        except Exception as e:
            logger.error(f"Error loading text files: {e}")
        
        # Load markdown files
        try:
            loader = DirectoryLoader(
                str(data_path),
                glob="**/*.md",
                loader_cls=TextLoader,
                loader_kwargs={"encoding": "utf-8"}
            )
            md_docs = loader.load()
            logger.info(f"Loaded {len(md_docs)} markdown documents")
            for doc in md_docs:
                logger.info(f"  - {doc.metadata.get('source', 'unknown')} ({len(doc.page_content)} chars)")
            documents.extend(md_docs)
        except Exception as e:
            logger.error(f"Error loading markdown files: {e}")
            import traceback
            logger.error(traceback.format_exc())

        # Load PDF files
        try:
            # DirectoryLoader doesn’t pass page breaks; use PyPDFLoader per-file for better chunking
            pdf_files = list(Path(data_path).glob("**/*.pdf"))
            pdf_total = 0
            for pdf_path in pdf_files:
                try:
                    pdf_loader = PyPDFLoader(str(pdf_path))
                    pdf_docs = pdf_loader.load()
                    documents.extend(pdf_docs)
                    pdf_total += len(pdf_docs)
                except Exception as pe:
                    logger.error(f"Error loading PDF {pdf_path}: {pe}")
            logger.info(f"Loaded {pdf_total} PDF pages from {len(pdf_files)} PDF files")
        except Exception as e:
            logger.error(f"Error loading PDF files: {e}")
        
        logger.info(f"Loaded {len(documents)} documents")
        return documents
    
    def add_document(self, content: str, metadata: dict = None) -> bool:
        """Add a new document to the knowledge base"""
        try:
            if metadata is None:
                metadata = {}
            
            doc = Document(page_content=content, metadata=metadata)
            chunks = self.text_splitter.split_documents([doc])
            
            if self.vectorstore is None:
                self._create_empty_vectorstore()
            
            self.vectorstore.add_documents(chunks)
            self.vectorstore.persist()
            
            logger.info(f"Added document with {len(chunks)} chunks")
            return True
        except Exception as e:
            logger.error(f"Error adding document: {e}")
            return False
    
    def query(self, question: str, k: int = 3) -> str:
        """Query the knowledge base"""
        try:
            if self.vectorstore is None:
                return "I don't have access to any information about this portfolio yet. Please provide me with some details or check back later."
            
            # Perform similarity search
            docs = self.vectorstore.similarity_search(question, k=k)
            
            if not docs:
                return "I don't have specific information about that topic in this portfolio. Could you rephrase your question or ask about something else?"
            
            # Combine relevant documents
            context = "\n\n".join([doc.page_content for doc in docs])
            
            # Return the context for the AI to use
            return f"Based on the portfolio information:\n\n{context}"
            
        except Exception as e:
            logger.error(f"Error querying RAG system: {e}")
            return "I'm having trouble accessing the portfolio information right now. Please try again later."
    
    def get_sources(self) -> List[str]:
        """Get all unique sources in the knowledge base"""
        try:
            if self.vectorstore is None:
                return []
            
            # Get all documents
            all_docs = self.vectorstore.get()
            
            # Extract unique sources
            sources = set()
            if 'metadatas' in all_docs:
                for metadata in all_docs['metadatas']:
                    if metadata and 'source' in metadata:
                        # Extract just the filename from the path
                        source_path = metadata['source']
                        source_name = Path(source_path).name if source_path else 'unknown'
                        sources.add(source_name)
            
            return sorted(list(sources))
        except Exception as e:
            logger.error(f"Error getting sources: {e}")
            return []
    
    def get_all_sources(self) -> List[str]:
        """Get all sources (alias for get_sources for compatibility)"""
        return self.get_sources()
    
    def refresh_documents(self):
        """Refresh documents from the data directory"""
        try:
            logger.info("Refreshing documents...")
            # Rebuild from scratch to avoid stale data
            self._initialize_vectorstore(force_reload=True)
            return True
        except Exception as e:
            logger.error(f"Error refreshing documents: {e}")
            return False
