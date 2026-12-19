import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with os.fdopen(
    os.open(root / ".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
) as output:
    for line in (root / ".env.example").read_text().splitlines():
        if line.endswith("="):
            line += secrets.token_urlsafe(48)
        print(line, file=output)
