import requests
import math
from agent import run_agent
EMBED_URL = "http://localhost:11434/api/embed"


# Turn a text into a list of numbers (a vector) that represents its meaning
def embed(text):
    data = {"model": "nomic-embed-text", "input": text}
    response = requests.post(EMBED_URL, json=data)
    return response.json()["embeddings"][0]

def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))       # multiply number by number, then add all
    size_a = math.sqrt(sum(x * x for x in a))    # "length" of arrow a
    size_b = math.sqrt(sum(y * y for y in b))    # "length" of arrow b
    return dot / (size_a * size_b)


# 1. Load the document and split it into chunks (one paragraph = one chunk)
with open("docs/notes.txt", "r", encoding="utf-8") as f:
    chunks = [p.strip() for p in f.read().split("\n\n") if p.strip()]

# 2. Embed every chunk once
chunk_vectors = [embed(c) for c in chunks]

# 3. Embed the question and score every chunk
question = input("Question: ")
q_vector = embed(question)
scores = [similarity(q_vector, v) for v in chunk_vectors]

# 4. Take the chunk with the highest score
best = scores.index(max(scores))
print("Best chunk:", chunks[best])
print("Score:", round(max(scores), 2))
# 5. Generation: give the best chunk + the question to the AI
RAG_PROMPT = (
    "Answer the question using only the context. "
    "If the answer is not in the context, say: I don't know."
)
answer = run_agent(RAG_PROMPT, f"Context:\n{chunks[best]}\n\nQuestion: {question}")
print("\nAI:", answer)
