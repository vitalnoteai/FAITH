"""FAITH_AGENCY=slug python3 -m faith.serve    one running copy for one agency"""
import os, sys
from waitress import serve
from . import settings
from .web import make

if __name__ == "__main__":
    if not (slug := os.environ.get("FAITH_AGENCY")) or not os.path.exists(settings.path(slug)): sys.exit("There's no agency with that short name." if slug else __doc__)
    serve(make(), host=os.environ.get("FAITH_LISTEN", "127.0.0.1"), port=int(os.environ.get("PORT", "8080")), threads=8)
