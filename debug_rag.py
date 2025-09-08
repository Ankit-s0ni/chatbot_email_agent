#!/usr/bin/env python3
"""Debug script to test RAG system directly"""

import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from rag_system import RAGSystem
from config.settings import settings

def debug_rag():
    print("=== RAG System Debug ===")
    print(f"Current working directory: {os.getcwd()}")
    print(f"Script location: {Path(__file__).parent}")
    print(f"Settings vector_db_path: {settings.vector_db_path}")
    
    # Check data directory
    data_dir = Path("data")
    print(f"\nChecking data directory: {data_dir.absolute()}")
    print(f"Data directory exists: {data_dir.exists()}")
    
    if data_dir.exists():
        files = list(data_dir.glob("*.md"))
        print(f"Found .md files: {files}")
    
    # Test RAG system
    print("\n=== Initializing RAG System ===")
    rag = RAGSystem()
    
    # Test query
    print("\n=== Testing Query ===")
    result = rag.query("What projects are in this portfolio?")
    print(f"Query result: {result}")
    
    # Check sources
    print("\n=== Checking Sources ===")
    sources = rag.get_sources()
    print(f"Sources: {sources}")

if __name__ == "__main__":
    debug_rag()
