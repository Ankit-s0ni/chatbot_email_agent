#!/usr/bin/env python3
"""
Script to refresh the RAG knowledge base
"""

import os
import sys
import shutil
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path.parent))

from dotenv import load_dotenv
load_dotenv()

from src.rag_system import RAGSystem
from config.settings import settings

def refresh_knowledge_base():
    """Refresh the RAG knowledge base"""
    print("🔄 Refreshing RAG knowledge base...")
    
    # Remove existing vector database
    vector_db_path = Path(settings.vector_db_path)
    if vector_db_path.exists():
        print(f"🗑️  Removing existing vector database: {vector_db_path}")
        shutil.rmtree(vector_db_path)
    
    # Initialize new RAG system (will recreate the database)
    print("📚 Creating new knowledge base...")
    rag_system = RAGSystem()
    
    # Test a query
    print("🧪 Testing knowledge base...")
    result = rag_system.query("What projects have been worked on?")
    print("📝 Test query result:")
    print(result[:200] + "..." if len(result) > 200 else result)
    
    sources = rag_system.get_all_sources()
    print(f"✅ Knowledge base refreshed successfully!")
    print(f"📖 Found {len(sources)} sources:")
    for source in sources:
        print(f"   - {source}")

if __name__ == "__main__":
    refresh_knowledge_base()
