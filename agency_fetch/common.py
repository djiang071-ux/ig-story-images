"""共用：資料夾、寫檔、終端機輸入、通知。"""
import csv
import getpass
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

# 資料一律放在家目錄，不放在程式資料夾（程式資料夾是公開的 GitHub，不能混進客戶資料）
DATA = Path(os.environ.get("AGENCY_DATA", str(Path.home() / "保單資料抓取")))


def today():
    return datetime.now().strftime("%Y-%m-%d")


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def init_dirs():
    os.umask(0o077)  # 有客戶資料：只有本人帳號讀得到
    DATA.mkdir(parents=True, exist_ok=True)
    os.chmod(DATA, 0o700)


def safe_name(s, limit=80):
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", str(s)).strip(" ._")
    return s[:limit] or "未命名"


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except FileNotFoundError:
        return default


def _replace(path, write):
    """先寫暫存檔再換上去，寫到一半當機也不會弄壞舊檔。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    os.replace(tmp, path)


def write_json(path, obj):
    _replace(path, lambda t: t.write_text(json.dumps(obj, ensure_ascii=False, indent=2), "utf-8"))


def write_text(path, text):
    _replace(path, lambda t: t.write_text(text, "utf-8"))


def write_csv(path, header, rows):
    def w(t):
        with open(t, "w", newline="", encoding="utf-8-sig") as f:
            c = csv.writer(f)
            c.writerow(header)
            c.writerows(rows)
    _replace(path, w)


def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def notify(msg, title="保單資料抓取"):
    if sys.platform != "darwin":
        return
    # 文字用參數傳進去，不拼進 AppleScript
    subprocess.run(["osascript", "-e", "on run a", "-e",
                    "display notification (item 1 of a) with title (item 2 of a)",
                    "-e", "end run", msg, title], capture_output=True)


class Terminal:
    """在終端機問問題。等你打字時，瀏覽器仍要繼續運作，所以輸入放在另一條執行緒。"""

    def say(self, msg=""):
        print(msg, flush=True)

    def ask(self, prompt, secret=False, pump=None):
        box = {}

        def work():
            try:
                box["v"] = getpass.getpass(prompt) if secret else input(prompt)
            except EOFError:
                box["v"] = None
            except Exception as e:  # noqa: BLE001 - 交回主執行緒處理
                box["e"] = e

        t = threading.Thread(target=work, daemon=True)
        t.start()
        while t.is_alive():
            if pump:
                pump()
            else:
                time.sleep(0.05)
        if "e" in box:
            raise box["e"]
        if box["v"] is None:
            raise SystemExit("沒有可以輸入的終端機，請在「終端機」裡執行。")
        return box["v"].strip() if not secret else box["v"]
