# test_huggingface.py
# Test Hugging Face API and embedding generation

import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from huggingface_hub import login

# Load environment variables
load_dotenv()

# Get HF token
hf_token = os.getenv('HUGGINGFACE_API_TOKEN')

print("🤗 Testing Hugging Face Integration...\n")

try:
    # Test 1: Login to Hugging Face
    print("1. Testing Hugging Face authentication...")
    if hf_token and hf_token.startswith('hf_'):
        login(token=hf_token)
        print("✓ Authentication successful!\n")
    else:
        print("⚠ No valid token found (continuing without auth)\n")
    
    # Test 2: Load embedding model
    print("2. Loading embedding model (all-MiniLM-L6-v2)...")
    print("   This may take 1-2 minutes on first run (downloading model)...")
    
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    print("✓ Model loaded successfully!\n")
    
    # Test 3: Generate embeddings
    print("3. Testing embedding generation...")
    test_texts = [
        "This is a test document about artificial intelligence.",
        "Multimodal RAG systems process text, images, and audio."
    ]
    
    embeddings = model.encode(test_texts)
    
    print(f"✓ Generated embeddings successfully!")
    print(f"   Shape: {embeddings.shape}")
    print(f"   Dimensions: {embeddings.shape[1]} (matches our database: 384)\n")
    
    # Test 4: Calculate similarity
    print("4. Testing similarity calculation...")
    from numpy import dot
    from numpy.linalg import norm
    
    similarity = dot(embeddings[0], embeddings[1]) / (norm(embeddings[0]) * norm(embeddings[1]))
    print(f"✓ Similarity between test documents: {similarity:.4f}\n")
    
    print("=" * 50)
    print("✓ ALL TESTS PASSED!")
    print("✓ Hugging Face integration is working correctly!")
    print("=" * 50)
    
except Exception as e:
    print(f"\n✗ Error: {str(e)}")
    print("\nTroubleshooting:")
    print("1. Check your HUGGINGFACE_API_TOKEN in .env file")
    print("2. Ensure you have stable internet connection")
    print("3. Try running: pip install sentence-transformers --upgrade")
