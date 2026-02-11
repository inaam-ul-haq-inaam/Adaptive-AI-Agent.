import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import StreamingResponse, HTMLResponse
from app.engine import ReasoningEngine
from app.brain import call_mistral, call_mistral_stream
from app.tools import get_current_datetime
from app.rag_native import (
    extract_text_from_pdf, 
    chunk_text, 
    save_native_db, 
    search_native_db
)

app = FastAPI()
engine = ReasoningEngine()

# --- PATH FIX ---
# os.getcwd() hamesha 'Adaptive-AI-Agent' folder ko pakre ga
BASE_DIR = os.getcwd() 
STORAGE_DIR = os.path.join(BASE_DIR, "storage")

# Ensure folder exists
if not os.path.exists(STORAGE_DIR):
    os.makedirs(STORAGE_DIR, exist_ok=True)

CURRENT_DOC = "default_session"

@app.get("/", response_class=HTMLResponse)
def home():
    index_path = os.path.join(BASE_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Index.html not found! Ensure it is in the root folder.</h1>"

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    global CURRENT_DOC
    
    # Absolute Path for the file
    file_path = os.path.join(STORAGE_DIR, file.filename)
    
    try:
        # File ko save karein
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        print(f"DEBUG: File saved at {file_path}")

        # Processing logic
        text = extract_text_from_pdf(file_path)
        chunks = chunk_text(text)
        
        db_name = file.filename.split(".")[0]
        # JSON file bhi storage mein jaye gi
        save_native_db(chunks, db_name)
        
        CURRENT_DOC = db_name
        
        return {
            "status": "Success", 
            "filename": file.filename, 
            "chunks_created": len(chunks)
        }
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return {"status": "Error", "message": str(e)}

@app.get("/ask")
def ask_ai(query: str):
    query_lower = query.lower()
    if any(word in query_lower for word in ["time", "date", "waqt"]):
        return {"mode": "TOOL_ROUTING", "answer": f"Current time: {get_current_datetime()}"}

    context = ""
    db_file = os.path.join(STORAGE_DIR, f"{CURRENT_DOC}.json")
    if os.path.exists(db_file):
        context = search_native_db(query, CURRENT_DOC)
    
    latency = engine.get_latency()
    mode = engine.select_mode(latency)
    
    enriched_query = f"Context: {context}\n\nQuestion: {query}" if context else query
    full_prompt = engine.get_prompt(mode, enriched_query)
    
    answer = call_mistral(full_prompt, mode)
    return {
        "network_latency": f"{latency:.2f}s",
        "reasoning_mode": mode,
        "answer": answer
    }

@app.get("/ask_stream")
def ask_ai_stream(query: str):
    context = ""
    db_file = os.path.join(STORAGE_DIR, f"{CURRENT_DOC}.json")
    if os.path.exists(db_file):
        context = search_native_db(query, CURRENT_DOC)

    latency = engine.get_latency()
    mode = engine.select_mode(latency)
    
    enriched_query = f"Context: {context}\n\nQuestion: {query}" if context else query
    full_prompt = engine.get_prompt(mode, enriched_query)

    return StreamingResponse(
        call_mistral_stream(full_prompt, mode), 
        media_type="text/plain"
    )