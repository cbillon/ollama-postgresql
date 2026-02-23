import os
import psycopg2
import requests
import json

PG_HOST = os.getenv("PG_HOST")
PG_USER = os.getenv("PG_USER")
PG_PASSWORD = os.getenv("PG_PASSWORD")
PG_DB = os.getenv("PG_DB")

OLLAMA_HOST = os.getenv("OLLAMA_HOST")
OLLAMA_EMBED_URL = f"{OLLAMA_HOST}/api/embeddings"
OLLAMA_TAGS_URL = f"{OLLAMA_HOST}/api/tags"
OLLAMA_PULL_URL = f"{OLLAMA_HOST}/api/pull"
OLLAMA_MODEL = "nomic-embed-text"

def ensure_ollama_model():
  try:
    response = requests.get(OLLAMA_TAGS_URL)
    models = response.json().get("models", [])

    if OLLAMA_MODEL not in models:
      print(f"Model '{OLLAMA_MODEL}' not found. Pulling the model...")
      pull_response = requests.post(OLLAMA_PULL_URL, json={"name": OLLAMA_MODEL})

      if pull_response.status_code == 200:
        print(f"Model {OLLAMA_MODEL} pull successfully!")
      else:
        print(f"Failed to pull model {OLLAMA_MODEL}. Status: {pull_response.status_code}")
    else:
      print(f"Model {OLLAMA_MODEL} already exists!")
  except requests.exceptions.RequestException as e:
    print(f"Error pulling model via Ollama API: {e}")

ensure_ollama_model()

conn = psycopg2.connect(
  dbname=PG_DB, user=PG_USER, password=PG_PASSWORD, host=PG_HOST
)
cur = conn.cursor()
# cur.execute (
#   "CREATE EXTENSION IF NOT EXISTS vector;CREATE TABLE IF NOT EXISTS embeddings (id SERIAL PRIMARY KEY, text TEXT NOT NULL, embedding VECTOR(768))"
# )
def embed_text(text):
  payload = {"model": OLLAMA_MODEL, "prompt": text}
  response = requests.post(OLLAMA_EMBED_URL, json=payload)

  if response.status_code == 200:
    return response.json().get("embedding")
  else:
    print("Error embedding text:", response.text)
    return None

text = "Hello, this an example of text embedding using Ollama and PGvector."

embedding = embed_text(text)

if embedding:
  cur.execute(
    "INSERT INTO embeddings (text, embedding) VALUES (%s, %s) RETURNING id",
    (text, embedding)
  )
  inserted_id = cur.fetchone()[0]
  conn.commit()
  print(f"Embedding stored successfully with ID {inserted_id}")

  cur.execute("SELECT id, text, embedding FROM embeddings ORDER by id DESC LIMIT 5;")
  rows = cur.fetchall()
  print("\n===== Stored Embeddings =====")
  for row in rows:
    print(f"ID: {row[0]}\nText: {row[1]}\nEmbedding (truncated): {str(row[2])[:100]}...\n")

cur.close()
conn.close()

print("Python application finished successfully. exiting...")
exit(0)