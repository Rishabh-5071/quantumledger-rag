# test_supabase.py
# Test Supabase connection

import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Get credentials
url = os.getenv('SUPABASE_URL')
key = os.getenv('SUPABASE_KEY')

print(f"Testing connection to: {url}")

try:
    # Create Supabase client
    supabase: Client = create_client(url, key)
    
    # Test query - get uploaded files count
    response = supabase.table('uploaded_files').select('*', count='exact').execute()
    
    print("✓ Connection successful!")
    print(f"✓ Database is ready")
    print(f"✓ Current file count: {len(response.data)}")
    
except Exception as e:
    print(f"✗ Connection failed: {str(e)}")
    print("Please check your SUPABASE_URL and SUPABASE_KEY in .env file")
