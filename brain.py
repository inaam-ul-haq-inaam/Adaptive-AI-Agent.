import os
import requests
import json
from dotenv import load_dotenv
from pathlib import Path

# .env file load karne ka sahi rasta
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

def call_mistral(prompt, mode):
    """Simple response ke liye (Existing logic)"""
    api_key = os.getenv("MISTRAL_API_KEY")
    url = "https://api.mistral.ai/v1/chat/completions"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    data = {
        "model": "mistral-tiny",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7 if mode == "DEEP" else 0.2
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return f"API Error {response.status_code}: {response.text}"
    except Exception as e:
        return f"Connection Error: {str(e)}"

def call_mistral_stream(prompt, mode):
    """Token-level streaming ke liye (Module 3 Bonus Requirement)"""
    api_key = os.getenv("MISTRAL_API_KEY")
    url = "https://api.mistral.ai/v1/chat/completions"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    data = {
        "model": "mistral-tiny",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7 if mode == "DEEP" else 0.2,
        "stream": True  # Streaming enable kar di
    }

    try:
        # Stream=True ke sath request bhej rahe hain
        response = requests.post(url, headers=headers, json=data, stream=True)
        
        for line in response.iter_lines():
            if line:
                # Mistral se aane wale chunks ko parse karna
                line_data = line.decode('utf-8')
                if line_data.startswith("data: "):
                    json_str = line_data[6:] # "data: " ko hatana
                    if json_str.strip() == "[DONE]":
                        break
                    
                    chunk = json.loads(json_str)
                    token = chunk['choices'][0]['delta'].get('content', '')
                    if token:
                        yield token # Ek ek token wapis bhejna
    except Exception as e:
        yield f"Streaming Error: {str(e)}"