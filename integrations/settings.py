"""Repo config and environment variables shared by all integrations."""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def load_config():
    return json.loads((ROOT / "config" / "sources.json").read_text())


def load_json(relative_path):
    return json.loads((ROOT / relative_path).read_text())


def env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is not set (see .env.example)")
    return value
