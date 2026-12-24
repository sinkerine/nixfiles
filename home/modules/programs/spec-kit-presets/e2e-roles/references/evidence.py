"""Capture one check outside the checkout. Missing result.json means incomplete."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def record(path, **fields):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(fields) + "\n")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("source", help="frozen revision or dirty snapshot ID")
    parser.add_argument("check")
    parser.add_argument("command", nargs="+")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="attempt-", dir=args.directory))
    print(attempt, flush=True)
    start = time.monotonic()
    record(attempt / "start.json", source=args.source, check=args.check,
           cwd=os.getcwd(), argv=args.command, started=time.time())
    with (attempt / "output.log").open("xb") as log:
        try:
            code = subprocess.call(args.command, stdout=log, stderr=subprocess.STDOUT)
        except OSError as error:
            log.write(str(error).encode())
            code = 127 if isinstance(error, FileNotFoundError) else 126
    if code < 0:
        code = 128 - code
    record(attempt / "result.json", exit=code, seconds=time.monotonic() - start)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
