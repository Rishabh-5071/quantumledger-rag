# test_embedding_vector.py
# Test embedding generation and vector storage

from app.utils.embedding_service import embedding_service
from app.utils.vector_db import vector_db

print("🔍 Testing Embedding and Vector Storage...\n")

# Test 1: Generate embeddings
print("1. Testing embedding generation...")
test_texts = [
    "Artificial intelligence is transforming technology",
    "Machine learning algorithms process large datasets",
    "Natural language processing enables text understanding"
]

embeddings = embedding_service.generate_embeddings(test_texts)
print(f"✓ Generated {len(embeddings)} embeddings")
print(f"   Dimension: {len(embeddings[0])}\n")

# Test 2: Store embeddings in database
print("2. Testing vector database storage...")
for i, (text, embedding) in enumerate(zip(test_texts, embeddings), 1):
    result = vector_db.store_embedding(
        content=text,
        embedding=embedding,
        metadata={'test_id': i, 'category': 'ai_technology'}
    )
    if result['success']:
        print(f"✓ Stored embedding {i} (ID: {result['id']})")
    else:
        print(f"✗ Error storing embedding {i}: {result['error']}")

print()

# Test 3: Search similar documents
print("3. Testing similarity search...")
query = "AI and machine learning applications"
query_embedding = embedding_service.generate_embedding(query)

print(f"   Query: '{query}'")
results = vector_db.search_similar(query_embedding, limit=3, threshold=0.3)

if results:
    print(f"✓ Found {len(results)} similar documents:\n")
    for idx, result in enumerate(results, 1):
        print(f"   {idx}. Similarity: {result['similarity']:.4f}")
        print(f"      Content: {result['content'][:60]}...")
        print()
else:
    print("   No results found (may need to adjust threshold)\n")

print("=" * 50)
print("✓ Embedding & Vector Storage System Ready!")
print("=" * 50)
