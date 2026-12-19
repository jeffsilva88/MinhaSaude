import platform
import subprocess
from pathlib import Path

import django
import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_runtime():
    assert platform.python_version() == (ROOT / ".python-version").read_text().strip()
    assert django.VERSION[:2] == (5, 2)
    assert psycopg.pq.version() > 0


def test_example_is_safe():
    values = dict(
        line.split("=", 1)
        for line in (ROOT / ".env.example").read_text().splitlines()
        if line and not line.startswith("#")
    )
    assert (
        values["DJANGO_SECRET_KEY"]
        == values["POSTGRES_PASSWORD"]
        == values["POSTGRES_ADMIN_PASSWORD"]
        == values["AUDIT_KEY"]
        == ""
    )
    assert values["DJANGO_DEBUG"] == "False"
    assert set(values["DJANGO_ALLOWED_HOSTS"].split(",")) == {"localhost", "127.0.0.1"}


@pytest.mark.parametrize(
    ("name", "ignored"),
    [
        (".env", True),
        (".env.local", True),
        ("server.key", True),
        ("backups/data.dump", True),
        (".env.example", False),
        ("uv.lock", False),
    ],
)
def test_git_rules(tmp_path, name, ignored):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    result = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", name],
        cwd=tmp_path,
    )
    assert result.returncode == (0 if ignored else 1)
