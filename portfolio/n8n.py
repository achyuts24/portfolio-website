"""
Clean up an exported n8n workflow before it is shown publicly.

n8n's "Download" leaves out saved credentials, but the file can still contain
API keys typed directly into nodes, test data saved in the workflow ("pinned
data") and internal IDs. This removes all of that and keeps only what is
needed to draw the workflow.
"""

import json
import re

SECRET_KEY = re.compile(r"(api[_-]?key|apikey|token|secret|password|passwd|authorization|bearer|private[_-]?key|client[_-]?secret)", re.I)
SECRET_VALUE = re.compile(r"^(sk-[A-Za-z0-9_-]{10,}|sk-ant-[A-Za-z0-9_-]{10,}|Bearer\s+\S{10,}|xox[abp]-\S+|gh[pousr]_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,})", re.I)
MASK = "•••• removed ••••"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_MASK = "hidden@example.com"
NODE_KEYS = ("parameters", "name", "type", "typeVersion", "position", "disabled", "notes", "notesInFlow")


class WorkflowError(ValueError):
    pass


def _mask(value, counter):
    if isinstance(value, dict):
        out = {}
        for key, val in value.items():
            if isinstance(val, str) and val and SECRET_KEY.search(key) and not val.startswith("={{"):
                out[key] = MASK
                counter[0] += 1
            else:
                out[key] = _mask(val, counter)
        return out
    if isinstance(value, list):
        return [_mask(v, counter) for v in value]
    if isinstance(value, str):
        if SECRET_VALUE.search(value.strip()):
            counter[0] += 1
            return MASK
        masked, found = EMAIL.subn(EMAIL_MASK, value)
        if found:
            counter[1] += found
            return masked
    return value


def clean_workflow(raw):
    """
    Return (clean_json_text, secrets_removed, emails_hidden).
    Raises WorkflowError if it isn't an n8n workflow.
    """
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8-sig")
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        raise WorkflowError("That isn't valid JSON. In n8n use the ⋯ menu → Download, and upload that file.")
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise WorkflowError("This doesn't look like an n8n workflow (no nodes found).")

    counter = [0, 0]
    nodes = []
    for node in data["nodes"]:
        if not isinstance(node, dict):
            continue
        nodes.append(_mask({k: node[k] for k in NODE_KEYS if k in node}, counter))
    cleaned = {
        "name": data.get("name", ""),
        "nodes": nodes,
        "connections": data.get("connections", {}),
    }
    return json.dumps(cleaned, ensure_ascii=False), counter[0], counter[1]
