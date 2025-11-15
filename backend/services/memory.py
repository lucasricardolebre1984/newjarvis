import os
try:
    import redis
except Exception:
    redis = None

class Memory:
    def __init__(self):
        url = os.getenv("REDIS_URL","").strip()
        self._fallback = {}
        self.r = None
        if url and redis is not None:
            try:
                self.r = redis.Redis.from_url(url, decode_responses=True)
                self.r.ping()
            except Exception:
                self.r = None

    def get(self, key): return self.r.get(key) if self.r else self._fallback.get(key)
    def set(self, key, value): 
        if self.r: self.r.set(key, value)
        else: self._fallback[key] = value
