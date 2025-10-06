# app/utils/validators.py
# Input validation utilities

from typing import Tuple

class InputValidator:
    """Validate user inputs"""
    
    def __init__(self):
        self.max_query_length = 1000
        self.min_query_length = 3
        self.max_file_size_mb = 50
    
    def validate_query(self, query: str) -> Tuple[bool, str]:
        """Validate RAG query"""
        if not query or not query.strip():
            return False, "Query cannot be empty"
        
        query = query.strip()
        
        if len(query) < self.min_query_length:
            return False, f"Query too short (minimum {self.min_query_length} characters)"
        
        if len(query) > self.max_query_length:
            return False, f"Query too long (maximum {self.max_query_length} characters)"
        
        return True, ""
    
    def validate_threshold(self, threshold: float) -> Tuple[bool, str]:
        """Validate similarity threshold"""
        if not isinstance(threshold, (int, float)):
            return False, "Threshold must be a number"
        
        if threshold < 0 or threshold > 1:
            return False, "Threshold must be between 0 and 1"
        
        return True, ""

# Singleton
input_validator = InputValidator()
