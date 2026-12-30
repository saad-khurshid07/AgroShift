import json
import os
import subprocess
import sys
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]
CANONICAL_SEEDS = BACKEND.parent / "data" / "seeds" / "v1"
API_SEEDS = BACKEND / "data" / "seeds" / "v1"


def test_api_seed_bundle_matches_the_canonical_versioned_catalog():
    canonical = {path.name: path.read_bytes() for path in CANONICAL_SEEDS.glob("*.json")}
    bundled = {path.name: path.read_bytes() for path in API_SEEDS.glob("*.json")}
    assert canonical
    assert bundled == canonical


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


def test_vercel_generated_hostname_is_allowed_for_host_and_csrf_checks():
    env = os.environ.copy()
    env.update({
        "DJANGO_DEBUG": "0",
        "DJANGO_SECRET_KEY": "test-only-secret",
        "DJANGO_ALLOWED_HOSTS": "agroshift-sooty.vercel.app",
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://agroshift-sooty.vercel.app",
        "VERCEL_URL": "agroshift-test-abc123.vercel.app",
    })
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json,os,sys;sys.path.insert(0,os.getcwd());"
            "from config.settings import ALLOWED_HOSTS,CSRF_TRUSTED_ORIGINS;"
            "print(json.dumps({'hosts':ALLOWED_HOSTS,'origins':CSRF_TRUSTED_ORIGINS}))",
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        check=True,
        text=True,
    )
    settings = json.loads(result.stdout)
    assert "agroshift-test-abc123.vercel.app" in settings["hosts"]
    assert "https://agroshift-test-abc123.vercel.app" in settings["origins"]

