"""Foreground supervisor for local review. Stop with Ctrl+C. No service registration."""
import subprocess
import sys
import time
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    command = [sys.executable, "-c",
               "import sys,runpy;sys.path.insert(0,'backend');"
               "sys.argv[0]='backend/manage.py';runpy.run_path(sys.argv[0],run_name='__main__')",
               "run_data_worker"]
    delay = 1
    while True:
        started = time.monotonic()
        child = subprocess.Popen(command, cwd=root)
        try:
            code = child.wait()
        except KeyboardInterrupt:
            if child.poll() is None:
                child.terminate()
                child.wait()
            return
        if code == 0:
            break
        if time.monotonic() - started > 60:
            delay = 1
        print(f"Worker exited ({code}). Restarting in {delay}s.", file=sys.stderr, flush=True)
        time.sleep(delay)
        delay = min(delay * 2, 30)


if __name__ == "__main__":
    main()
