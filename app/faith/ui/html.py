"""Safe page pieces. A plain string is escaped wherever it lands. Only Markup made here goes through as it is."""
import secrets
from markupsafe import Markup, escape

def j(*xs):
    """Joins pieces. None, False and '' vanish, lists open up, strings are escaped."""
    out = []
    for x in xs:
        if x is None or x is False or x == "": continue
        if isinstance(x, (list, tuple)) or (hasattr(x, "__iter__") and not isinstance(x, (str, Markup, dict))): out.append(j(*x))
        else: out.append(escape(x))
    return Markup("").join(out)

VOID = {"input", "img", "br", "hr", "meta", "link", "source"}

def attrs(d):
    out = []
    for k, v in d.items():
        if v is None or v is False: continue
        k = "class" if k == "cls" else k.rstrip("_").replace("_", "-")
        out.append(Markup(" {}").format(Markup(k)) if v is True else Markup(' {}="{}"').format(Markup(k), v))
    return Markup("").join(out)

def el(tag, *kids, **a):
    """el('div', 'words', cls='panel', data_id='7') gives <div class="panel" data-id="7">words</div>"""
    t = Markup(tag)
    return Markup("<{}{}>").format(t, attrs(a)) if tag in VOID else Markup("<{}{}>{}</{}>").format(t, attrs(a), j(*kids), t)

def csrf():
    from flask import g
    me = g.get("me") or {}; return j(el("input", type="hidden", name="csrf", value=me.get("csrf", "")), el("input", type="hidden", name="once", value=secrets.token_urlsafe(12)) if "real_role" in me else "")          # once: this form's own number, so one press does one thing (once.py). Patients' and offices' pages have their own sign-in and don't carry it

def hidden(**kv):
    return j(el("input", type="hidden", name=k, value=v) for k, v in kv.items() if v is not None)

def post(url, *kids, **a):
    """A form that changes something. The sign-in's own token goes with it, or the server refuses."""
    return el("form", csrf(), *kids, method="post", action=url, **a)
