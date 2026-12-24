"""Read new BL_MONTH markers on Linux or Windows. Run after loading a save."""
import argparse
import csv
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import time

import psutil


def default_log():
    if os.name == "nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            base = Path(os.path.expandvars(winreg.QueryValueEx(key, "Personal")[0]))
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    return base / "Paradox Interactive/Stellaris/logs/game.log"


def snapshot(proc):
    threads = {t.id: t.user_time + t.system_time for t in proc.threads()}
    return time.monotonic(), threads, psutil.net_io_counters()


def measure(prev, curr):
    start, old, a = prev
    end, new, b = curr
    dt = end - start
    busy = {tid: max(0, new[tid] - old[tid]) for tid in old.keys() & new.keys()}
    tid = max(busy, key=busy.get, default=None)
    rate = lambda value: round(value / dt, 2)
    return [round(dt, 4), rate(30), tid, rate(100 * busy.get(tid, 0)),
            rate(100 * sum(busy.values())), rate(b.bytes_sent - a.bytes_sent),
            rate(b.bytes_recv - a.bytes_recv), b.dropin - a.dropin, b.dropout - a.dropout]


def follow(log, proc, output):
    writer = csv.writer(output)
    writer.writerow("utc date seconds days_s tid busiest_pct cpu_pct host_tx_Bs host_rx_Bs host_drop_in host_drop_out".split())
    log.seek(0, 2)
    prev = None
    pending = b""
    print("Waiting for BL_MONTH ...", flush=True)
    while True:
        chunk = log.read()
        if not chunk:
            if log.tell() > os.fstat(log.fileno()).st_size or not proc.is_running():
                raise SystemExit("Log reset or game closed; restart monitor.")
            time.sleep(.05)
            continue
        *lines, pending = (pending + chunk).split(b"\n")
        dates = [line.split(b"BL_MONTH ", 1)[1].decode(errors="replace").strip()
                 for line in lines if b"BL_MONTH " in line]
        if not dates:
            continue
        curr = snapshot(proc)
        if len(dates) > 1 or (prev and curr[0] - prev[0] < .1):
            print("Buffered markers; resetting sample.")
            prev = None
            continue
        if prev:
            row = measure(prev, curr)
            writer.writerow([datetime.now(timezone.utc).isoformat(), dates[0], *row])
            output.flush()
            print(f"{dates[0]} | {row[1]} days/s | {row[0]} s/month | "
                  f"thread {row[2]}: {row[3]}% | CPU {row[4]}% | "
                  f"host TX/RX {row[5]}/{row[6]} B/s", flush=True)
        else:
            print("First marker:", dates[0], flush=True)
        prev = curr


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--out", default=datetime.now().strftime("ticks-%Y%m%d-%H%M%S.csv"))
    args = parser.parse_args()
    try:
        proc = psutil.Process(args.pid) if args.pid else next(
            (p for p in psutil.process_iter(["name"])
             if (p.info["name"] or "").lower() in ("stellaris", "stellaris.exe")), None)
        if not proc:
            sys.exit("Start Stellaris or specify --pid.")
        with (args.log or default_log()).open("rb") as log, open(args.out, "x", newline="", encoding="utf-8") as out:
            follow(log, proc, out)
    except KeyboardInterrupt:
        pass
    except (OSError, psutil.Error) as error:
        sys.exit(str(error))
