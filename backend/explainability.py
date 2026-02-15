import re
from collections import Counter

_WORD = re.compile(r"[A-Za-z0-9']+")

def simple_overlap_explain(a: str, b: str, top_k: int = 8) -> str:
    """
    Beginner-friendly explainability:
    shows top overlapping tokens between two tickets.
    """
    ta = [t.lower() for t in _WORD.findall(a)]
    tb = [t.lower() for t in _WORD.findall(b)]

    ca = Counter(ta)
    cb = Counter(tb)

    overlap = []
    for w in ca:
        if w in cb:
            overlap.append((w, min(ca[w], cb[w])))

    overlap.sort(key=lambda x: x[1], reverse=True)
    top = overlap[:top_k]

    if not top:
        return "No strong keyword overlap found (still may be semantically similar via SBERT)."

    return "Overlapping keywords: " + ", ".join([f"{w}({c})" for w, c in top])