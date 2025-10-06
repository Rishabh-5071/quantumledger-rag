# app/utils/auth.py
import os
import jwt
from functools import wraps
from flask import request, jsonify
from dotenv import load_dotenv

load_dotenv()

SUPABASE_JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

def verify_jwt_token(token):
    """Verify JWT token from Supabase"""
    try:
        payload = jwt.decode(
            token,
            SUPABASE_JWT_SECRET,
            algorithms=['HS256'],
            audience='authenticated'
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception('Token has expired')
    except jwt.InvalidTokenError as e:
        raise Exception(f'Invalid token: {str(e)}')

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        print(f"🔍 Auth header: {auth_header[:50] if auth_header else 'None'}...")
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            print("❌ No token found")
            return jsonify({'error': 'Authentication token is missing'}), 401
        
        try:
            payload = verify_jwt_token(token)
            request.user_id = payload['sub']
            print(f"✅ Token verified for user: {payload['sub']}")
        except Exception as e:
            print(f"❌ Token verification failed: {str(e)}")
            return jsonify({'error': f'Invalid token: {str(e)}'}), 401
        
        return f(*args, **kwargs)
    
    return decorated
