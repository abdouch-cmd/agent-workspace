import os
import json
import math
import requests

EMBED_URL = "http://localhost:11434/api/embed"
CACHE_FILE = "embeddings_cache.json"
MIN_SCORE = 0.6


# Turn a text into a vector (a list of numbers that represents its meaning)
def embed(text):
    data = {"model": "nomic-embed-text", "input": text}
    response = requests.post(EMBED_URL, json=data)
    return response.json()["embeddings"][0]


# Close to 1 = same meaning, close to 0 = unrelated
def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    size_a = math.sqrt(sum(x * x for x in a))
    size_b = math.sqrt(sum(y * y for y in b))
    return dot / (size_a * size_b)


# Load every .txt and .md file in a folder and split them into chunks
def load_chunks(folder):
    chunks = []
    sources = []
    for name in os.listdir(folder):
        if not name.endswith((".txt", ".md")):
            continue
        with open(os.path.join(folder, name), "r", encoding="utf-8") as f:
            for p in f.read().split("\n\n"):
                if p.strip():
                    chunks.append(p.strip())
                    sources.append(name)
    return chunks, sources


# Embed the chunks, but reuse the vectors we saved last time
def embed_chunks(chunks):
    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)

    vectors = []
    for c in chunks:
        if c not in cache:
            cache[c] = embed("search_document: " + c)
        vectors.append(cache[c])

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    return vectors


# NEW: search the docs and return the best chunks as one text
def search_docs(question):
    chunks, sources = load_chunks("docs")
    chunk_vectors = embed_chunks(chunks)
    q_vector = embed("search_query: " + question)
    scores = [similarity(q_vector, v) for v in chunk_vectors]

    pairs = sorted(zip(scores, chunks, sources), reverse=True)
    top = [f"[{source}] {chunk}" for score, chunk, source in pairs[:3] if score >= MIN_SCORE]

    if not top:
        return "No relevant information found in the docs."
    return "\n\n".join(top)


# Test: only runs with "python rag.py", not when another file imports rag
if __name__ == "__main__":
    from agent import run_agent

    question = input("Question: ")
    context = search_docs(question)
    print("\nContext:\n" + context)

    RAG_PROMPT = (
        "Answer only the question that is asked, using only the context. "
        "If the answer is not in the context, say: I don't know."
    )
    answer = run_agent(RAG_PROMPT, f"Context:\n{context}\n\nQuestion: {question}")
    print("\nAI:", answer)
