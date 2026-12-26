"""FAITH_AGENCY=slug python3 -m faith.serve    one running copy for one agency"""
import os
from waitress import serve
from .web import make

if __name__ == "__main__":
    serve(make(), host=os.environ.get("FAITH_LISTEN", "127.0.0.1"), port=int(os.environ.get("PORT", "8080")), threads=8)
