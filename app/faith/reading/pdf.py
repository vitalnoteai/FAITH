"""A PDF into the text of each page, with the pdftotext program on this computer. Nothing is sent anywhere."""
import subprocess

def pages(data):
    """[the text of each page], laid out the way it's printed. A page with no text on it, such as a scan, is "" and goes to a person."""
    if not bytes(data[:1024]).lstrip().startswith(b"%PDF"): raise ValueError("This isn't a PDF")
    r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=bytes(data), capture_output=True, timeout=60)
    if r.returncode: raise ValueError("FAITH couldn't open this PDF")
    out = r.stdout.decode("utf-8", "replace").split("\f")
    return [p.strip("\n") if p.strip() else "" for p in (out[:-1] if not out[-1].strip() else out)]
