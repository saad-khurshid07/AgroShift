import json
import os
import subprocess
import sys
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def test_neon_vercel_postgres_environment_names_are_supported():
    env = os.environ.copy()
    for name in (
        "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST", "POSTGRES_PORT",
    ):
        env.pop(name, None)
    env.update({
        "DJANGO_DEBUG": "1",
        "DJANGO_SECRET_KEY": "test-only-secret",
        "POSTGRES_DATABASE": "neon_test_db",
        "POSTGRES_PGUSER": "neon_test_user",
        "POSTGRES_PGPASSWORD": "test-only-password",
        "POSTGRES_PGHOST": "ep-test.neon.tech",
    })
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json,os,sys;sys.path.insert(0,os.getcwd());"
            "from config.settings import DATABASES;print(json.dumps(DATABASES['default']))",
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        check=True,
        text=True,
    )
    database = json.loads(result.stdout)
    assert database["NAME"] == "neon_test_db"
    assert database["USER"] == "neon_test_user"
    assert database["PASSWORD"] == "test-only-password"
    assert database["HOST"] == "ep-test.neon.tech"
    assert database["PORT"] == "5432"

