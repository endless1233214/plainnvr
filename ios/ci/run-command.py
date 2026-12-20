"""Bound a CI command and preserve its output without collecting app data."""
import os
import signal
import subprocess
import sys
from pathlib import Path

log, seconds, *command = sys.argv[1:]
Path(log).parent.mkdir(parents=True, exist_ok=True)
with open(log, "w") as output:
    child = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        result = child.wait(timeout=int(seconds))
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGTERM)
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
        output.write("\nCI command exceeded its bounded timeout.\n")
        result = 124
print(Path(log).read_text(errors="replace"))
sys.exit(result)
