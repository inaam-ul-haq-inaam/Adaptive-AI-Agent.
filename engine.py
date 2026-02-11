import time
import requests
import os

class ReasoningEngine:
    def __init__(self):
        # Modes define karein - Instructions ko sakht kar diya gaya hai
        self.modes = {
            "FAST": "Give a direct, one-sentence answer based ONLY on the provided context.",
            "STANDARD": "Reason through the provided context in 3 logical steps before answering. Do not use placeholders.",
            "DEEP": "Perform a deep Chain-of-Thought analysis. Break down the provided context, verify facts, and provide a detailed conclusion. Avoid generic templates."
        }

    def get_latency(self):
        # Latency check karne ka native tareeqa
        try:
            start = time.time()
            # Mistral ki API ko ping karke real-time delay check karna
            requests.get("https://api.mistral.ai", timeout=2) 
            return time.time() - start
        except:
            return 1.2 # Agar net slow ho ya timeout ho toh 'FAST' mode trigger karein

    def select_mode(self, latency):
        if latency < 0.4: return "DEEP"      # Fast internet = Deep thinking
        elif latency < 0.8: return "STANDARD" # Medium internet
        else: return "FAST"                  # Slow internet = Quick answer

    def get_prompt(self, mode, user_query):
        system_instructions = self.modes[mode]
        # Final prompt jo AI ko placeholders use karne se rokta hai
        return (
            f"System: {system_instructions}\n"
            f"Mandatory: Do not use bracketed placeholders like [key topic] or [specific topic]. "
            f"If the information is in the context, state it. If not, say 'Information not found in document'.\n"
            f"User: {user_query}"
        )