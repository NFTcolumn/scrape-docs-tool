#!/usr/bin/env python3
"""
Query script for the documentation vector database.
Usage: python query_docs.py "your question" [--db-path path/to/docs.db] [--top-k 5]
"""

import sqlite3
import argparse
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Tuple
import json
from pathlib import Path

class DocsQuerier:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Check if database exists
        if not Path(db_path).exists():
            raise FileNotFoundError(f"Database not found: {db_path}")
    
    def search(self, query: str, top_k: int = 5) -> List[Tuple[float, str, str, str]]:
        """Search for similar documents using vector similarity."""
        # Encode the query
        query_embedding = self.model.encode(query)
        query_embedding_norm = query_embedding / np.linalg.norm(query_embedding)
        
        # Get all documents from database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT url, title, content, embedding FROM documents")
        
        results = []
        
        for row in cursor.fetchall():
            url, title, content, embedding_blob = row
            
            # Decode embedding
            doc_embedding = np.frombuffer(embedding_blob, dtype=np.float32)
            doc_embedding_norm = doc_embedding / np.linalg.norm(doc_embedding)
            
            # Calculate cosine similarity
            similarity = np.dot(query_embedding_norm, doc_embedding_norm)
            
            results.append((similarity, url, title, content))
        
        conn.close()
        
        # Sort by similarity (highest first) and return top-k
        results.sort(key=lambda x: x[0], reverse=True)
        return results[:top_k]
    
    def format_results(self, results: List[Tuple[float, str, str, str]]) -> str:
        """Format search results for display."""
        if not results:
            return "No results found."
        
        output = []
        for i, (similarity, url, title, content) in enumerate(results, 1):
            output.append(f"## Result {i} (Similarity: {similarity:.3f})")
            output.append(f"**Title:** {title}")
            output.append(f"**URL:** {url}")
            output.append(f"**Content Preview:** {content[:300]}...")
            output.append("-" * 50)
        
        return "\n".join(output)

def main():
    parser = argparse.ArgumentParser(description="Query documentation vector database")
    parser.add_argument("query", help="Your search query")
    parser.add_argument("--db-path", "-d", default="docs_vectordb/docs.db", 
                       help="Path to the vector database")
    parser.add_argument("--top-k", "-k", type=int, default=5,
                       help="Number of results to return")
    
    args = parser.parse_args()
    
    try:
        querier = DocsQuerier(args.db_path)
        results = querier.search(args.query, args.top_k)
        
        print(f"Search Query: {args.query}")
        print("=" * 60)
        print(querier.format_results(results))
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()