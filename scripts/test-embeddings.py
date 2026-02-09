"""
Test embedding quality for RAG implementation.

This script helps evaluate embedding model performance for code/documentation.
"""

import os
import json
from typing import List, Tuple
import numpy as np
from openai import OpenAI


class EmbeddingQualityTester:
    """Test embedding quality for code search"""
    
    def __init__(self, api_key: str = None):
        self.client = OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY'))
        self.model = "text-embedding-3-small"
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for text"""
        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )
        return response.data[0].embedding
    
    def cosine_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        a = np.array(emb1)
        b = np.array(emb2)
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    def test_code_similarity(self):
        """Test embedding similarity for code samples"""
        
        # Test cases: (query, relevant_code, irrelevant_code)
        test_cases = [
            (
                "authentication implementation",
                "def authenticate_user(email, password):\n    user = db.get_user(email)\n    return check_password(user, password)",
                "def calculate_total(items):\n    return sum(item.price for item in items)"
            ),
            (
                "database connection pool",
                "pool = ConnectionPool(max_connections=10, host='localhost')",
                "logger.info('Application started')"
            ),
            (
                "error handling pattern",
                "try:\n    result = api_call()\nexcept APIError as e:\n    logger.error(f'API failed: {e}')\n    return fallback_value",
                "def format_date(date):\n    return date.strftime('%Y-%m-%d')"
            )
        ]
        
        print("Testing embedding quality...\n")
        print(f"Model: {self.model}")
        print("=" * 70)
        
        total_relevant = 0
        total_irrelevant = 0
        passed = 0
        
        for i, (query, relevant, irrelevant) in enumerate(test_cases, 1):
            query_emb = self.embed_text(query)
            relevant_emb = self.embed_text(relevant)
            irrelevant_emb = self.embed_text(irrelevant)
            
            relevant_score = self.cosine_similarity(query_emb, relevant_emb)
            irrelevant_score = self.cosine_similarity(query_emb, irrelevant_emb)
            
            total_relevant += relevant_score
            total_irrelevant += irrelevant_score
            
            test_passed = relevant_score > irrelevant_score
            if test_passed:
                passed += 1
            
            print(f"\nTest {i}: {query}")
            print(f"  Relevant similarity:   {relevant_score:.4f}")
            print(f"  Irrelevant similarity: {irrelevant_score:.4f}")
            print(f"  Status: {'✓ PASS' if test_passed else '✗ FAIL'}")
        
        print("\n" + "=" * 70)
        print(f"\nResults:")
        print(f"  Tests passed: {passed}/{len(test_cases)}")
        print(f"  Avg relevant score:   {total_relevant/len(test_cases):.4f}")
        print(f"  Avg irrelevant score: {total_irrelevant/len(test_cases):.4f}")
        print(f"  Separation margin:    {(total_relevant - total_irrelevant)/len(test_cases):.4f}")
        
        if passed == len(test_cases):
            print("\n✓ All tests passed! Embeddings are working well for code search.")
        else:
            print(f"\n⚠ {len(test_cases) - passed} test(s) failed. Consider:")
            print("  - Using a different embedding model")
            print("  - Adjusting chunk size")
            print("  - Adding more context to chunks")


def main():
    print("Embedding Quality Tester for RAG")
    print()
    
    tester = EmbeddingQualityTester()
    tester.test_code_similarity()


if __name__ == '__main__':
    main()
