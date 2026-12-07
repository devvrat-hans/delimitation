"""Thermal guard: pause this project's computations if the CPU gets too hot.

Every few seconds reads the hottest SMC CPU sensor. If it reaches PAUSE_AT,
all Python processes started from this repository's virtualenv are paused
(SIGSTOP); they are resumed (SIGCONT) once the hottest sensor is below
RESUME_AT. A reading is logged every minute, on every pause/resume, and whenever it
is at or above HIGH_AT (90 C), to logs/thermal_guard.log.
"""
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smc_temps import cpu_temps  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = str(ROOT / ".venv" / "bin" / "python")
PAUSE_AT = float(os.environ.get("PAUSE_AT", 85))
RESUME_AT = float(os.environ.get("RESUME_AT", 72))
HIGH_AT = float(os.environ.get("HIGH_AT", 90))  # every reading at or above this is logged
LOG = ROOT / "logs" / "thermal_guard.log"


def _cwd_is_root(pids):
    """Which of these pids have this repository as their working directory."""
    if not pids:
        return set()
    out = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fpn", "-p", ",".join(map(str, pids))],
                         capture_output=True, text=True).stdout
    ok, cur = set(), None
    for line in out.splitlines():
        if line.startswith("p"):
            cur = int(line[1:])
        elif line.startswith("n") and cur is not None and line[1:] == str(ROOT):
            ok.add(cur)
    return ok


def project_pids():
    out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    pids, relative = [], []
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if VENV_PY in cmd or ("python" in cmd and "scripts/0" in cmd and str(ROOT) in cmd):
            pids.append(int(pid))
        elif cmd.startswith(".venv/bin/python"):  # started with a relative path: check its folder
            relative.append(int(pid))
    pids += sorted(_cwd_is_root(relative))
    return [p for p in pids if p != os.getpid()]


def log(msg):
    with open(LOG, "a") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def main():
    paused = False
    last_log = 0
    log(f"guard started: pause at >= {PAUSE_AT} C, resume at <= {RESUME_AT} C, log every reading >= {HIGH_AT} C")
    for p in project_pids():  # a previous guard may have left processes paused
        try:
            os.kill(p, signal.SIGCONT)
        except ProcessLookupError:
            pass
    while True:
        try:
            t = cpu_temps()
            hot = max(t.values()) if t else float("nan")
        except Exception as e:  # noqa: BLE001
            log(f"sensor read failed: {e}")
            time.sleep(5)
            continue
        if hot >= HIGH_AT:
            log(f"HIGH   max={hot:.1f} C  paused={paused}")
        if not paused and hot >= PAUSE_AT:
            pids = project_pids()
            for p in pids:
                try:
                    os.kill(p, signal.SIGSTOP)
                except ProcessLookupError:
                    pass
            paused = True
            log(f"PAUSE  max={hot:.1f} C  ({len(pids)} processes stopped)")
        elif paused and hot <= RESUME_AT:
            pids = project_pids()
            for p in pids:
                try:
                    os.kill(p, signal.SIGCONT)
                except ProcessLookupError:
                    pass
            paused = False
            log(f"RESUME max={hot:.1f} C  ({len(pids)} processes continued)")
        elif paused:
            # keep any newly started project process paused too
            for p in project_pids():
                try:
                    os.kill(p, signal.SIGSTOP)
                except ProcessLookupError:
                    pass
        if time.time() - last_log >= 60:
            log(f"max={hot:.1f} C  paused={paused}")
            last_log = time.time()
        time.sleep(0.5)


if __name__ == "__main__":
    main()
