"""Passkeys, checked here in plain Python (WebAuthn, ES256 on the P-256 curve). A passkey is a key that never leaves the person's own phone. The phone
signs a challenge FAITH made a moment ago, and only the half that can't sign anything is kept here. Checking a signature uses nothing secret, so
slow and simple is fine. It takes about a hundredth of a second.

    made(client, attestation, origin, rp)              a new passkey: (its id, x, y, the count) when everything about it is right
    signed(client, data, signature, origin, rp, x, y)  a sign-in: the new count
    challenge_in(client)                               which challenge the phone says it signed
Anything wrong raises Bad, and nothing says which part it was to the person at the door."""
import base64, hashlib, json
from hmac import compare_digest

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff; N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
class Bad(Exception): pass

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def raw(t):
    try: return base64.b64decode(str(t).encode() + b"=" * (-len(str(t)) % 4), altchars=b"-_", validate=True)
    except ValueError: raise Bad("not base64")

# ---- The curve

def on_curve(x, y): return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x - 3 * x + B)) % P == 0
def add(a, b):
    if a is None: return b
    if b is None: return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0: return None
    m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) if a == b else (b[1] - a[1]) * pow(b[0] - a[0], -1, P); x = (m * m - a[0] - b[0]) % P
    return x, (m * (a[0] - x) - a[1]) % P
def times(k, a):
    out = None
    while k: out = add(out, a) if k & 1 else out; a = add(a, a); k >>= 1
    return out
def verify(x, y, message, signature):
    """Whether this key signed these bytes."""
    try: r, s = der(signature)
    except (IndexError, Bad): return False
    if not (0 < r < N and 0 < s < N and on_curve(x, y)): return False
    e = int.from_bytes(hashlib.sha256(message).digest()); w = pow(s, -1, N); q = add(times(e * w % N, G), times(r * w % N, (x, y))); return q is not None and q[0] % N == r
def der(b):
    """The two numbers in a signature, written the one way that's allowed."""
    if len(b) < 8 or b[0] != 0x30 or b[1] != len(b) - 2: raise Bad("not a signature")
    out, i = [], 2
    for _ in "rs":
        n = b[i + 1]; v = b[i + 2:i + 2 + n]
        if b[i] != 2 or not n or len(v) != n or v[0] & 0x80 or n > 1 and v[0] == 0 and not v[1] & 0x80: raise Bad("not a signature")
        out.append(int.from_bytes(v)); i += 2 + n
    if i != len(b): raise Bad("more after the signature")
    return out

# ---- What the phone sends back

def cbor(b, i=0, deep=0):
    """The few parts of CBOR a passkey uses. Returns (the value, where it ended)."""
    if deep > 6 or i >= len(b): raise Bad("not a passkey")
    kind, n = b[i] >> 5, b[i] & 31; i += 1
    if n > 23:
        size = {24: 1, 25: 2, 26: 4, 27: 8}.get(n)
        if not size or kind == 7 or i + size > len(b): raise Bad("not a passkey")
        n = int.from_bytes(b[i:i + size]); i += size
    if kind == 0: return n, i
    if kind == 1: return -1 - n, i
    if kind in (2, 3):
        if i + n > len(b): raise Bad("not a passkey")
        return b[i:i + n] if kind == 2 else b[i:i + n].decode("utf-8", "replace"), i + n
    if kind in (4, 5) and n <= 64:
        l = []
        for _ in range(n * (kind - 3)): v, i = cbor(b, i, deep + 1); l.append(v)
        if kind == 4: return l, i
        if any(isinstance(k, (list, dict)) for k in l[::2]): raise Bad("not a passkey")
        return dict(zip(l[::2], l[1::2])), i
    if kind == 7 and n in (20, 21, 22): return {20: False, 21: True, 22: None}[n], i
    raise Bad("not a passkey")

def told(client):
    try: d = json.loads(client)
    except ValueError: raise Bad("not a passkey")
    if not isinstance(d, dict): raise Bad("not a passkey")
    return d
def challenge_in(client): return str(told(client).get("challenge") or "")
def right_place(client, kind, origin):
    """It was signed for this very page, so a look-alike site gets nothing it can use."""
    d = told(client)
    if d.get("type") != kind or d.get("origin") != origin or d.get("crossOrigin"): raise Bad("signed somewhere else")
def right_phone(data, rp):
    """This site's key, a person was there, and the phone checked who they are with a finger, a face or its own code."""
    if len(data) < 37 or not compare_digest(data[:32], hashlib.sha256(rp.encode()).digest()): raise Bad("another site's passkey")
    if data[32] & 0x05 != 0x05: raise Bad("nobody was checked")
    return int.from_bytes(data[33:37])

def made(client, attestation, origin, rp):
    right_place(client, "webauthn.create", origin); a, _ = cbor(attestation)
    data = a.get("authData") if isinstance(a, dict) else None
    if not isinstance(data, bytes): raise Bad("not a passkey")
    uses = right_phone(data, rp)
    if not data[32] & 0x40 or len(data) < 55: raise Bad("no key in it")
    n = int.from_bytes(data[53:55]); id_ = data[55:55 + n]; k, _ = cbor(data, 55 + n)
    if not 16 <= n <= 1023 or len(id_) != n or not isinstance(k, dict) or (k.get(1), k.get(3), k.get(-1)) != (2, -7, 1) or not all(isinstance(k.get(i), bytes) and len(k[i]) == 32 for i in (-2, -3)): raise Bad("not a kind of key FAITH takes")
    x, y = int.from_bytes(k[-2]), int.from_bytes(k[-3])
    if not on_curve(x, y): raise Bad("not a key")
    return b64(id_), str(x), str(y), uses

def signed(client, data, signature, origin, rp, x, y, uses):
    """uses: the count from last time. A count that doesn't go up means somebody copied the key."""
    right_place(client, "webauthn.get", origin); now = right_phone(data, rp)
    if not verify(int(x), int(y), data + hashlib.sha256(client).digest(), signature): raise Bad("the signature is wrong")
    if (now or uses) and now <= uses: raise Bad("the count went back")
    return now
