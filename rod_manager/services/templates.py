"""Template rendering service using Jinja2."""
from __future__ import annotations
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from datetime import datetime

_env_cache = None


def get_env(templates_dir: Path) -> Environment:
    global _env_cache
    if _env_cache is None:
        env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
            enable_async=False,
        )
        env.globals["now"] = lambda: datetime.utcnow()
        _env_cache = env
    return _env_cache


def render_template(templates_dir: Path, name: str, context: dict) -> str:
    env = get_env(templates_dir)
    tpl = env.get_template(name)
    return tpl.render(**context)
