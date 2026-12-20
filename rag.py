import requests
import math
from agent import run_agent
import os
import json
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

# Load every .txt and .md file in a folder and split them into chunks.
# Also remember which file each chunk comes from.
def load_chunks(folder):
    chunks = []
    sources = []
    for name in os.listdir(folder):
        if not name.endswith((".txt", ".md")):
            continue  # skip other files
        with open(os.path.join(folder, name), "r", encoding="utf-8") as f:
            for p in f.read().split("\n\n"):
                if p.strip():
                    chunks.append(p.strip())
                    sources.append(name)
    return chunks, sources

CACHE_FILE = "embeddings_cache.json"


# Embed the chunks, but reuse the vectors we saved last time
def embed_chunks(chunks):
    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)  # {chunk text: vector}

    new = 0
    vectors = []
    for c in chunks:
        if c not in cache:  # new or changed chunk -> embed it
            cache[c] = embed("search_document: " + c)
            new += 1
        vectors.append(cache[c])

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f)

    print(f"Embedded {new} new chunks, {len(chunks) - new} from cache")
    return vectors
# 1. Load all documents
chunks, sources = load_chunks("docs")
print(f"Loaded {len(chunks)} chunks")

# 2. Embed every chunk (uses the cache)
chunk_vectors = embed_chunks(chunks)

# 3. Embed the question and score every chunk
question = input("Question: ")
q_vector = embed(question)
scores = [similarity(q_vector, v) for v in chunk_vectors]

# 4. Sort chunks by score (best first) and keep the top 3
# 4. Keep the top 3, but only chunks that are similar enough
MIN_SCORE = 0.6
pairs = sorted(zip(scores, chunks, sources), reverse=True)
top_chunks = [chunk for score, chunk, source in pairs[:3] if score >= MIN_SCORE]
context = "\n\n".join(top_chunks)

print("\nTop chunks:")
for score, chunk, source in pairs[:3]:
    print(f"  {round(score, 3)}  [{source}]  {chunk}")

# 5. Generation: give the best chunk + the question to the AI
RAG_PROMPT = (
    "Answer only the question that is asked, using only the context. "
    "Ignore parts of the context that are not about the question. "
    "If the answer is not in the context, say: I don't know."
)
answer = run_agent(RAG_PROMPT, f"Context:\n{context}\n\nQuestion: {question}")
