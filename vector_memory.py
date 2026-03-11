import os
import json
import logging
import threading
from datetime import datetime

logger = logging.getLogger(__name__)

# Lazy loaded libraries to prevent slow daemon boot times
np = None
cosine_similarity = None
TfidfVectorizer = None

class VectorMemory:
    def __init__(self, memory_dir="~/.hotwire"):
        self.memory_dir = os.path.expanduser(memory_dir)
        os.makedirs(self.memory_dir, exist_ok=True)
        self.db_path = os.path.join(self.memory_dir, "vector_memory.json")
        self.memory_lock = threading.Lock()
        
        # Load memory file into RAM (suitable for small/medium histories)
        self.records = []
        self.vectorizer = None
        self.tfidf_matrix = None
        self.is_fitted = False
        
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    self.records = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load vector memory: {e}")

    def _ensure_libraries(self):
        """Lazy loads the ML model and math libraries only when actively doing semantic work."""
        global np, cosine_similarity, TfidfVectorizer
        if np is None:
            import numpy as np
            from sklearn.metrics.pairwise import cosine_similarity
            from sklearn.feature_extraction.text import TfidfVectorizer

    def _rebuild_index(self):
        """Rebuilds the TF-IDF matrix from all historical text."""
        if not self.records:
            return
            
        texts = [f"User asked: {r['prompt']}\nAI responded: {r['response']}" for r in self.records]
        
        # Using a very lightweight local semantic math model
        global TfidfVectorizer
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)
        self.is_fitted = True

    def _save(self):
        with self.memory_lock:
            try:
                with open(self.db_path, "w", encoding="utf-8") as f:
                    json.dump(self.records, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.error(f"Failed to save vector memory: {e}")

    def add_memory_async(self, prompt: str, response: str):
        """Spawns a background thread to calculate Dense Math Embeddings without freezing the UI."""
        thread = threading.Thread(target=self._embed_and_save, args=(prompt, response))
        thread.daemon = True
        thread.start()

    def _embed_and_save(self, prompt: str, response: str):
        try:
            record = {
                "timestamp": datetime.now().isoformat(),
                "prompt": prompt,
                "response": response
            }
            with self.memory_lock:
                self.records.append(record)
                # Force index rebuild on next semantic search request
                self.is_fitted = False
            self._save()
            print("🧠 [Semantic Memory Saved]")
        except Exception as e:
            logger.error(f"Error embedding memory: {e}")

    def search(self, query: str, top_k: int = 3):
        """Converts query to a sparse semantic vector and finds closest matching historical conversations."""
        try:
            if not self.records:
                return []
            self._ensure_libraries()
            
            with self.memory_lock:
                if not self.is_fitted:
                    self._rebuild_index()
                
                if not self.is_fitted or self.tfidf_matrix is None:
                    return []
                    
                # Calculate sparse cosine similarity
                global cosine_similarity, np
                query_vec = self.vectorizer.transform([query])
                similarities = cosine_similarity(query_vec, self.tfidf_matrix)[0]
                
                # Get top k indices
                top_indices = np.argsort(similarities)[-top_k:][::-1]
                
                results = []
                for i in top_indices:
                    score = float(similarities[i])
                    if score > 0.05:  # TF-IDF scores scale lower than Dense embeddings
                        results.append({
                            "score": score,
                            "prompt": self.records[i]["prompt"],
                            "response": self.records[i]["response"],
                            "timestamp": self.records[i]["timestamp"]
                        })
                return results
        except Exception as e:
            logger.error(f"Error searching memory: {e}")
            return []

# Singleton Instance
memory_db = VectorMemory()
