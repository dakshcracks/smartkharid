"""Wait for the Gemini daily quota reset (00:00 Pacific = 13:30 IST), then voice + render reels #7-#16 at idle CPU priority."""
import datetime as dt, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
start = dt.datetime.now().replace(hour=13, minute=40, second=0, microsecond=0)
while dt.datetime.now() < start:
    time.sleep(30)
SLUGS = ["laptopram", "speakerip", "driver", "gyro", "budsbattery", "fastcharge", "gps", "pd", "amoled", "wetgrind"]
for s in SLUGS:
    print(f"== {s} {dt.datetime.now():%H:%M}", flush=True)
    r = subprocess.run([sys.executable, str(ROOT / "engine/reels_pack2.py"), s], cwd=ROOT, creationflags=0x40,  # IDLE_PRIORITY_CLASS
                       capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:], flush=True)
print("BATCH DONE", flush=True)
