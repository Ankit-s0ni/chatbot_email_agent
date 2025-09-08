#!/usr/bin/env python3
"""
Test script to verify RAG functionality
"""

import os
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path.parent))

from dotenv import load_dotenv
load_dotenv()

from src.rag_system import RAGSystem

def test_rag_system():
    """Test the RAG system functionality"""
    print("🧪 Testing RAG System...")
    
    rag = RAGSystem()
    
    # Test queries
    test_queries = [
        "What projects have you worked on?",
        "Tell me about your experience",
        "What skills do you have?",
        "How can I contact you?",
        "What is your background?"
    ]
    
    for query in test_queries:
        print(f"\n❓ Query: {query}")
        result = rag.query(query)
        print(f"📝 Answer: {result[:150]}...")
        print("-" * 50)

if __name__ == "__main__":
    test_rag_system()
