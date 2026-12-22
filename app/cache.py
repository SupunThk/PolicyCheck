import hashlib
from typing import Optional
import time


class ResposeCache:
    def __init__(self,ttl_seconds:int = 300):

        self.ttl = ttl_seconds
        self._cache:dict[str,dict] = {}
        self._hits = 0
        self._misses = 0

    def _make_key(self,text:str)->str:

        normalize =  text.lower().strip()
        return hashlib.sha256(normalize.encode()).hexdigest()

    def get(self,text:str)->Optional[str]:

        key = self._make_key(text)

        if key in self._cache:

            entry = self._cache(key)

            if time.time() - entry["timestamp"] < self.ttl:
                self._hits+=1
                return entry["response"]

            else:
                del self._cache["key"]

        self._misses +=1
        return None

    def set(self,query:str,text:str)->None:

        key = self._make_key(text)

        self._cache[key]={
            "response":text,
            "timestamp":time.tim,
            "query":query
        }

    def stats(self)->dict:

        total = self._hits+self._misses
        hit_rate = self._hits/total if total > 0 else 0.0
        return {
            "hits":self._hits,
            "misses":self._misses,
            "hit rate":hit_rate,
            "cache entrys":len(self._cache)
        }

    



