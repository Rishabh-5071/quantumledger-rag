from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

print("Testing Groq API with Llama 3.2 3B...\n")

# List available models first
try:
    models = client.models.list()
    print("Available models:")
    for model in models.data[:5]:  # Show first 5
        print(f"  - {model.id}")
    print()
except Exception as e:
    print(f"Could not list models: {e}\n")

# Test with the correct model
try:
    response = client.chat.completions.create(
        model="llama-3.2-3b-preview",  # This should work
        messages=[
            {
                "role": "system",
                "content": "You are a helpful assistant for a multimodal RAG system."
            },
            {
                "role": "user",
                "content": "What is a multimodal RAG system? Explain in one sentence."
            }
        ],
        temperature=0.1,
        max_tokens=100
    )

    print("Response:")
    print(response.choices[0].message.content)
    print("\n✓ Groq API working!")
    print(f"✓ Model: {response.model}")
    print(f"✓ Tokens used: {response.usage.total_tokens}")

except Exception as e:
    print(f"❌ Error: {e}")
    print("\nTrying alternative model: llama-3.1-8b-instant")
    
    # Fallback to a guaranteed working model
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "user",
                "content": "Say 'Hello from Groq!'"
            }
        ]
    )
    print(response.choices[0].message.content)
