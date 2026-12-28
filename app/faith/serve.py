"""FAITH_AGENCY=slug python3 -m faith.serve    one running copy for one agency"""
import os, sys
from waitress import serve
from . import settings
from .web import make

def run():
    """FAITH_HTTP=1 is for one computer on its own. Anywhere else something in front of FAITH holds the certificate and passes plain requests on, so FAITH says the address is https, because to everybody using it that's what it is."""
    serve(make(), host=os.environ.get("FAITH_LISTEN", "127.0.0.1"), port=int(os.environ.get("PORT", "8080")), threads=8, url_scheme="http" if os.environ.get("FAITH_HTTP") == "1" else "https")

if __name__ == "__main__":
    if not (slug := os.environ.get("FAITH_AGENCY")) or not os.path.exists(settings.path(slug)): sys.exit("There's no agency with that short name." if slug else __doc__)
    run()
