# app/utils/error_handler.py
# Centralized error handling

from typing import Dict, Tuple

class ErrorHandler:
    """Handle errors with user-friendly messages"""
    
    @staticmethod
    def format_error(error: Exception, context: str = "") -> Tuple[Dict, int]:
        """
        Format error for API response
        
        Args:
            error: The exception that occurred
            context: Additional context about where error occurred
            
        Returns:
            Tuple of (response_dict, status_code)
        """
        error_type = type(error).__name__
        error_msg = str(error)
        
        # Map errors to user-friendly messages
        error_messages = {
            "ConnectionError": "Database connection failed. Please try again.",
            "TimeoutError": "Request timed out. Please try again.",
            "ValueError": "Invalid input provided.",
            "KeyError": "Missing required field in request.",
            "FileNotFoundError": "File not found.",
            "PermissionError": "Permission denied.",
        }
        
        # Get user-friendly message
        user_message = error_messages.get(error_type, "An unexpected error occurred.")
        
        # Add context if provided
        if context:
            user_message = f"{context}: {user_message}"
        
        return {
            "success": False,
            "error": user_message,
            "error_type": error_type,
            "details": error_msg if error_msg else None
        }, 500

# Singleton
error_handler = ErrorHandler()
