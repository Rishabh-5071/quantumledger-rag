# auth.py - Authentication middleware for Supabase JWT tokens

import jwt
import os
from functools import wraps
from flask import request, jsonify
from dotenv import load_dotenv

load_dotenv()

SUPABASE_JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

def verify_token(token):
    """
    Verify Supabase JWT token and extract user_id
    """
    try:
        # Decode JWT token
        payload = jwt.decode(
            token,
            SUPABASE_JWT_SECRET,
            algorithms=['HS256'],
            audience='authenticated'
        )
        
        # Extract user ID from 'sub' claim
        user_id = payload.get('sub')
        
        if not user_id:
            return None
            
        return user_id
        
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
    except Exception as e:
        print(f"Token verification error: {e}")
        return None

def require_auth(f):
    """
    Decorator to protect routes with authentication
    Usage: @require_auth
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            return jsonify({'error': 'No authorization header'}), 401
        
        # Extract token from "Bearer <token>"
        parts = auth_header.split()
        
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Invalid authorization header format'}), 401
        
        token = parts[1]
        
        # Verify token and get user_id
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Attach user_id to request object
        request.user_id = user_id
        
        return f(*args, **kwargs)
    
    return decorated_function

def get_current_user_id():
    """
    Get the current authenticated user's ID from the request
    """
    return getattr(request, 'user_id', None)
