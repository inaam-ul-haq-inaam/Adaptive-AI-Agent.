import os
import json
import PyPDF2
import numpy as np
import requests
from dotenv import load_dotenv
from pathlib import Path

# Rasta set karein (Main folder ke andar storage)
BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"

# .env load karein
env_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=env_path)

def extract_text_from_pdf(pdf_path):
    """PDF se sara text nikalta hai"""
    text = ""
    try:
        # Ensure path is a string
        with open(str(pdf_path), "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += " ".join(page_text.split()) + " "
    except Exception as e:
        print(f"Extraction Error: {e}")
    return text.strip()

def chunk_text(text, chunk_size=1000, overlap=200):
    """Bara chunk size taake AI ko puri baat samajh aaye"""
    if not text:
        return []
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunks.append(text[i:i + chunk_size])
    return chunks

def get_mistral_embedding(text):
    """Mistral API se text ka vector mangwata hai"""
    api_key = os.getenv("MISTRAL_API_KEY")
    url = "https://api.mistral.ai/v1/embeddings"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    data = {
        "model": "mistral-embed",
        "input": [text]
    }
    
    try:
        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 200:
            return response.json()['data'][0]['embedding']
        else:
            print(f"Embedding API Error: {response.text}")
            return None
    except Exception as e:
        print(f"Connection Error: {e}")
        return None

def cosine_similarity(v1, v2):
    """Math check for similarity"""
    v1 = np.array(v1)
    v2 = np.array(v2)
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

def save_native_db(chunks, repo_name):
    """Embeddings generate karke JSON mein save karna"""
    db_data = []
    print(f"Processing {len(chunks)} chunks for {repo_name}...")
    
    for i, chunk in enumerate(chunks):
        embedding = get_mistral_embedding(chunk)
        if embedding:
            db_data.append({
                "id": i,
                "content": chunk,
                "vector": embedding
            })
    
    # Storage folder create karein agar nahi hai
    STORAGE_DIR.mkdir(exist_ok=True)
    storage_file = STORAGE_DIR / f"{repo_name}.json"
    
    with open(storage_file, "w", encoding="utf-8") as f:
        json.dump(db_data, f)
    
    print(f"✅ JSON Database saved at: {storage_file}")
    return str(storage_file)

def search_native_db(query, repo_name, top_k=3):
    """JSON DB mein search karna"""
    query_vector = get_mistral_embedding(query)
    if not query_vector:
        return ""

    db_path = STORAGE_DIR / f"{repo_name}.json"
    if not db_path.exists():
        print(f"❌ Database file not found at: {db_path}")
        return ""

    with open(db_path, "r", encoding="utf-8") as f:
        db_data = json.load(f)

    results = []
    for item in db_data:
        score = cosine_similarity(query_vector, item["vector"])
        results.append((score, item["content"]))

    results.sort(key=lambda x: x[0], reverse=True)
    context = "\n".join([res[1] for res in results[:top_k]])
    return context