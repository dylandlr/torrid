"""Draft task definitions and their schema checks. Each check returns a list of problems."""
import re

CASE_FIELDS = ["name", "role", "title", "hello", "ask", "request", "why", "history",
               "decide", "opt1", "end1", "opt2", "end2"]


def _text(d, key, cap):
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        return [f"{key} missing"]
    return [f"{key} over {cap} chars"] if len(v) > cap else []


def check_case(d):
    out = []
    for k in CASE_FIELDS:
        cap = 60 if k in ("ask", "why", "opt1", "opt2") else 40 if k in ("name", "role", "title") else 260
        out += _text(d, k, cap)
    return out


def check_lines(d):
    lines = d.get("lines")
    if not isinstance(lines, list) or not 2 <= len(lines) <= 6:
        return ["lines must be a list of 2-6 items"]
    out = []
    for i, ln in enumerate(lines):
        if not isinstance(ln, dict):
            out.append(f"line {i} not an object")
            continue
        out += [f"line {i}: {p}" for p in _text(ln, "label", 60) + _text(ln, "answer", 260)]
    return out


def check_quest(d):
    out = _text(d, "title", 40)
    steps = d.get("journal")
    if not isinstance(steps, list) or not 2 <= len(steps) <= 4:
        out.append("journal must list 2-4 steps")
    else:
        out += [f"journal {i} over 160 chars" for i, s in enumerate(steps) if not isinstance(s, str) or len(s) > 160]
    barks = d.get("barks")
    if not isinstance(barks, list) or len(barks) != 3:
        out.append("barks must list 3 items")
    else:
        out += [f"bark {i} over 140 chars" for i, s in enumerate(barks) if not isinstance(s, str) or len(s) > 140]
    return out


TASKS = {
    "case": ("Write one new resident enquiry for the upper rooms, in the same shape as the existing cases. "
             "The resident has a small domestic mystery that the player solves by inspecting an object upstairs, "
             "then picks one of two fair resolutions. Return JSON with keys: " + ", ".join(CASE_FIELDS) +
             ". hello is their greeting; ask/why are player questions; request/history are their answers; "
             "decide is what they say once the evidence is found; opt1/opt2 are the two choices; end1/end2 the replies.",
             check_case),
    "voice": ("Dita, the market porter, is asked new questions. Write {n} exchanges in her established voice. "
              "Return JSON {{\"lines\": [{{\"label\": player question, \"answer\": Dita's reply}}, ...]}}.",
              check_lines),
    "quest": ("Write a short side quest for The Second Throat: Iven, who mends nets, is offered more by the Aquarium "
              "for a live widow lantern than a month of fishing pays. The player can offer him a cold berth for a live release. "
              "Return JSON {\"title\": str, \"journal\": [2-4 journal steps], \"barks\": [3 ambient lines overheard on the quay]}.",
              check_quest),
}


def json_block(text):
    """Pull the first JSON object out of a reply, tolerating code fences and stray thinking."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i, ch in enumerate(text[start:], start):
        depth += ch == "{"
        depth -= ch == "}"
        if depth == 0:
            return text[start:i + 1]
    return None
