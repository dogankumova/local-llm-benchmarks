"""Shared HTTP settings for the bench scripts.

Environment variables:
  BENCH_KEY    API key, sent as "Authorization: Bearer <key>" (leave unset for servers without a key)
  BENCH_MODEL  model name sent in each request (some servers check it; default "model")
"""
import os

MODEL = os.environ.get("BENCH_MODEL", "model")


def headers(key=None):
    # A non-default User-Agent: some proxies (e.g. Cloudflare) answer 403 to Python's "Python-urllib/x.y".
    h = {"Content-Type": "application/json", "User-Agent": "local-llm-benchmarks/1.0"}
    key = key if key is not None else os.environ.get("BENCH_KEY", "")
    if key:
        h["Authorization"] = "Bearer " + key
    return h
