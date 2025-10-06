from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

print("="*60)
print("Testing Groq API with Llama 3.1 8B")
print("="*60)

response = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[
        {
            "role": "system",
            "content": "You are a helpful assistant for a multimodal RAG system. Provide concise, accurate answers based on the given context."
        },
        {
            "role": "user",
            "content": "Explain what is a multimodal RAG system in 2 sentences."
        }
    ],
    temperature=0.1,
    max_tokens=150
)

answer = response.choices[0].message.content

print(f"\nQuestion: Explain what is a multimodal RAG system in 2 sentences.")
print(f"\nAnswer:\n{answer}")
print(f"\n{'='*60}")
print(f"✓ Model: {response.model}")
print(f"✓ Tokens used: {response.usage.total_tokens}")
print(f"✓ Input tokens: {response.usage.prompt_tokens}")
print(f"✓ Output tokens: {response.usage.completion_tokens}")
print(f"{'='*60}")
print("\n✓ Groq API fully functional! Ready for RAG integration.")
