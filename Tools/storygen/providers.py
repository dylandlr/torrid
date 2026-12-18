"""Provider switch for story drafting.

authored (default)  The current path. Story text is written by hand or by the coding agent in
                    Tools/upper_story.py, Tools/water_story.py and Docs/VeyStory. No model is called.
local               An OpenAI-compatible server on this machine, normally llama-server started by
                    Tools/StoryLocal.ps1. Free, offline, no account.

Choose with --provider or TORRID_STORY_PROVIDER. Nothing selects local unless asked.
"""
import json
import os
import urllib.request

DEFAULT = "authored"
LOCAL_URL = "http://127.0.0.1:8080/v1"


class AuthoredOnly(RuntimeError):
    pass


def choose(name=None):
    name = (name or os.environ.get("TORRID_STORY_PROVIDER") or DEFAULT).strip().lower()
    if name == "authored":
        return Authored()
    if name == "local":
        return Local(os.environ.get("TORRID_STORY_URL", LOCAL_URL))
    raise ValueError(f"Unknown story provider {name!r}. Use authored or local.")


class Authored:
    name = "authored"

    def chat(self, system, user, **_):
        raise AuthoredOnly("The authored provider drafts nothing. Write the record by hand in "
                           "Tools/upper_story.py or Tools/water_story.py, or rerun with --provider local.")


class Local:
    name = "local"

    def __init__(self, url):
        host = url.split("//", 1)[-1].split("/", 1)[0].split(":")[0]
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("The local provider only talks to this machine")
        self.url = url.rstrip("/")

    def chat(self, system, user, temperature=0.8, max_tokens=900, seed=None):
        body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "temperature": temperature, "top_p": 0.95, "max_tokens": max_tokens,
                "cache_prompt": True, "response_format": {"type": "json_object"}}
        if seed is not None:
            body["seed"] = seed
        req = urllib.request.Request(self.url + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=int(os.environ.get("TORRID_STORY_TIMEOUT", "3600"))) as r:
            data = json.load(r)
        msg = data["choices"][0]["message"]
        return msg.get("content") or "", data.get("model", "local"), data.get("usage", {})
