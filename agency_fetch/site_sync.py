"""把抓到的保單價值、解約金寫進「值得墉有」網站的保單價值紀錄（vals）。

只做一件事：在網站已經有的保單（用保單號碼對應）加一筆價值紀錄。
不新增客戶或保單，不改你手動填的任何東西。寫之前先給你看、先備份，寫完再讀回來核對。
主機位置和金鑰讀 Mac 上原本的 cloud.env，程式裡不寫。
"""
import hashlib
import json
import os
import re
import shlex
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

from common import DATA, read_csv, read_json, write_json
from tables import PERF

ENV = Path(os.environ.get("AGENCY_CLOUD_ENV", str(Path.home() / "wealth-site/deploy/cloud.env")))
BACKUP = DATA / "網站備份"
LAST = BACKUP / "最近一次.json"
UID = int(os.environ.get("AGENCY_SITE_UID", "1"))
FRESH_DAYS, JUMP = 3, 0.3
CUR = [("台幣", r"台幣|臺幣|TWD|NTD|NT\$"), ("美元", r"美元|美金|USD"), ("人民幣", r"人民幣|CNY|RMB"), ("澳幣", r"澳幣|澳元|AUD"),
       ("歐元", r"歐元|EUR"), ("日圓", r"日圓|日幣|日元|JPY"), ("港幣", r"港幣|港元|HKD"), ("紐幣", r"紐幣|紐元|NZD"),
       ("英鎊", r"英鎊|GBP"), ("加幣", r"加幣|加元|CAD"), ("南非幣", r"南非|ZAR")]

READ = r"""
import json,os,sqlite3,sys
q=json.load(sys.stdin); d=sqlite3.connect('file:'+os.path.expanduser('~/wealth-app/app.db')+'?mode=ro',uri=True,timeout=20)
r=d.execute("select v from kv where uid=? and k='crm'",(q['uid'],)).fetchone(); n=d.execute('select name from users where id=?',(q['uid'],)).fetchone()
print(json.dumps({'v':r and r[0],'name':n and n[0]}))
"""
# 寫入前在同一個交易裡再比對一次：這段時間網站上有人改過，就不寫
WRITE = r"""
import hashlib,json,os,sqlite3,sys,time
q=json.load(sys.stdin); d=sqlite3.connect(os.path.expanduser('~/wealth-app/app.db'),timeout=20,isolation_level=None)
d.execute('begin immediate')
r=d.execute("select v from kv where uid=? and k='crm'",(q['uid'],)).fetchone()
if not r or hashlib.sha256(r[0].encode()).hexdigest()!=q['old']:
    d.execute('rollback'); print(json.dumps({'ok':False})); sys.exit()
b=os.path.expanduser('~/backup/agency_fetch'); os.makedirs(b,mode=0o700,exist_ok=True)
p=os.path.join(b,'crm_%d_%s.json'%(q['uid'],q['stamp'])); f=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(f,'w',encoding='utf-8') as h: h.write(r[0])
c=d.execute("update kv set v=?,updated=? where uid=? and k='crm'",(q['new'],int(time.time()),q['uid'])).rowcount
if c!=1: d.execute('rollback'); print(json.dumps({'ok':False})); sys.exit()
d.execute('commit'); print(json.dumps({'ok':True,'backup':p}))
"""


def available():
    return ENV.exists()


def cloud():
    if not ENV.exists():
        raise SystemExit("找不到網站的連線設定：%s（要在平常更新網站的那台 Mac 上執行）" % ENV)
    v = dict(re.findall(r"^\s*(?:export\s+)?(CLOUD_\w+)=[\"']?([^\"'\n#]*)", ENV.read_text("utf-8"), re.M))
    if not v.get("CLOUD_HOST") or not v.get("CLOUD_KEY"):
        raise SystemExit("cloud.env 裡沒有 CLOUD_HOST 或 CLOUD_KEY")
    return v["CLOUD_HOST"].strip(), os.path.expanduser(os.path.expandvars(v["CLOUD_KEY"].strip()))


def remote(script, payload):
    host, key = cloud()
    r = subprocess.run(["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "worth@" + host,
                        "python3 -c " + shlex.quote(script)],
                       input=json.dumps(payload), capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError("連不上網站主機或讀寫失敗：" + (r.stderr.strip().splitlines() or ["沒有訊息"])[-1][:200])
    return json.loads(r.stdout)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm_no(s):
    return re.sub(r"[\s\-－]", "", str(s or "")).upper()


def norm_cur(s):
    return next((n for n, rx in CUR if re.search(rx, s or "", re.I)), (s or "").strip())


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except ValueError:
        return 0.0


def fmt(x):
    return ("%.2f" % x).rstrip("0").rstrip(".")


def short(c):
    return re.sub(r"人壽|保險|股份有限公司|產物|\s", "", c or "").replace("臺", "台")


def mark(d, v, cv):
    return "auto|%s|%s|%s" % (d, v, cv)


def is_auto(e):
    """程式寫的、而且之後沒人改過。你在網站上改過其中一格，就當成手動紀錄，不再動它。"""
    return e.get("src") == mark(e.get("date"), e.get("v"), e.get("cv"))


def plan(crm, rows, today=None):
    """直接改 crm，回傳 (要寫的, 要人工看的, 網站沒有的)。"""
    today = today or date.today()
    idx = {}
    for c in crm.get("clients") or []:
        for x in c.get("policies") or []:
            if norm_no(x.get("no")):
                idx.setdefault(norm_no(x["no"]), []).append((c, x))
    do, check, missing = [], [], []
    for r in rows:
        no, v, cv = r["保單號碼"], num(r["保單價值"]), num(r["解約金"])
        tag = "%s %s" % (r["公司"], no)
        try:
            got = datetime.strptime(r["擷取時間"][:10], "%Y-%m-%d").date()
        except ValueError:
            continue
        if today - got > timedelta(days=FRESH_DAYS):
            continue  # 這次沒讀到的公司，不拿舊資料去寫
        hit = idx.get(norm_no(no), [])
        if not hit:
            missing.append("%s %s" % (tag, r["商品名稱"]))
            continue
        if len(hit) > 1:
            check.append("%s：網站上有 %d 張同號碼的保單" % (tag, len(hit)))
            continue
        c, x = hit[0]
        who = "%s %s" % (c.get("name") or "（沒有姓名）", tag)
        a, b = short(x.get("company")), short(r["公司"])
        if a and b and a not in b and b not in a:
            check.append("%s：網站上寫的公司是 %s" % (who, x["company"]))
            continue
        if v <= 0:
            check.append("%s：沒有讀到保單價值" % who)
            continue
        site_cur, cur = norm_cur(x.get("cur")) or "台幣", norm_cur(r["幣別"])
        if (cur and cur != site_cur) or (not cur and site_cur != "台幣"):
            check.append("%s：幣別對不上（網站 %s、經代區 %s）" % (who, site_cur, cur or "沒寫"))
            continue
        d = r["評價日"] if re.fullmatch(r"\d{4}-\d\d-\d\d", r["評價日"] or "") else got.isoformat()
        if d > today.isoformat():
            check.append("%s：評價日 %s 在未來" % (who, d))
            continue
        vals = [e for e in (x.get("vals") or []) if isinstance(e, dict)]
        hand = [e for e in vals if not is_auto(e) and e.get("date") == d and num(e.get("v"))]
        if hand:  # 同一天你自己記過，以你的為準
            if abs(num(hand[0]["v"]) - v) >= 1:
                check.append("%s：%s 你手動記的是 %s、經代區是 %s，沒有改" % (who, d, hand[0]["v"], fmt(v)))
            continue
        past = sorted((e for e in vals if num(e.get("v")) and (e.get("date") or "") <= d), key=lambda e: e["date"])
        prev = past[-1] if past else None
        if prev and abs(v / num(prev["v"]) - 1) > JUMP:
            check.append("%s：%s → %s，變動超過 30%%，請自己確認後手動填" % (who, prev["v"], fmt(v)))
            continue
        new = {"date": d, "v": fmt(v), "cv": fmt(cv) if cv > 0 else ""}
        new["src"] = mark(d, new["v"], new["cv"])
        if new in vals:
            continue
        # 自動紀錄一個月只留最新一筆，歷次紀錄才不會太長；手動記的都不動
        if any(is_auto(e) and (e.get("date") or "")[:7] == d[:7] and e["date"] > d for e in vals):
            continue
        x["vals"] = [e for e in (x.get("vals") or []) if not (
            isinstance(e, dict) and is_auto(e) and (e.get("date") or "")[:7] == d[:7])] + [new]
        msg = "%s：%s %s%s%s" % (who, d, fmt(v), site_cur, "（上次 %s）" % prev["v"] if prev else "（第一筆）")
        if num((x.get("loan") or {}).get("val")):
            msg += "　※借款區有手填價值，借款比率仍用手填的"
        do.append(msg)
    return do, check, missing


def show(ui, title, lines, limit=60):
    if lines:
        ui.say("\n%s（%d）" % (title, len(lines)))
        for x in lines[:limit]:
            ui.say("  " + x)
        if len(lines) > limit:
            ui.say("  …還有 %d 筆" % (len(lines) - limit))


def sync(ui):
    rows = read_csv(PERF / "保單績效_最新.csv")
    if not rows:
        raise SystemExit("還沒有績效資料，請先選 1 抓保單績效。")
    got = remote(READ, {"uid": UID})
    if not got["v"]:
        raise SystemExit("網站上這個帳號沒有客戶資料。")
    old = got["v"]
    crm = json.loads(old)
    do, check, missing = plan(crm, rows)
    show(ui, "✅ 要寫進網站", do)
    show(ui, "👀 沒有寫，請你看一下", check)
    show(ui, "➖ 網站上找不到這個保單號碼，沒有寫", missing)
    if not do:
        ui.say("\n網站不用更新。")
        return 0
    ui.say("\n會寫進「%s」的帳號。請先關掉所有打開的值得墉有網頁（手機也是），否則舊畫面可能把新資料蓋掉。" % (got["name"] or UID))
    if ui.ask("確定寫入 %d 筆嗎？(y/n)：" % len(do)).lower() != "y":
        ui.say("沒有寫入。")
        return 0
    new, stamp = json.dumps(crm, ensure_ascii=False, separators=(",", ":")), datetime.now().strftime("%Y%m%d_%H%M%S")
    local = BACKUP / ("crm_%s.json" % stamp)
    write_json(local, {"uid": UID, "v": old})
    if not remote(WRITE, {"uid": UID, "old": sha(old), "new": new, "stamp": stamp})["ok"]:
        ui.say("⚠️ 剛才網站上的客戶資料有變動，為了不蓋掉，沒有寫入。請再執行一次。")
        return 1
    write_json(LAST, {"file": local.name, "after": sha(new)})
    if remote(READ, {"uid": UID})["v"] != new:
        ui.say("⚠️ 寫入後讀回來不一樣，可能有網頁還開著。請重新整理網站確認。")
        return 1
    ui.say("✅ 已寫入 %d 筆，讀回來核對一致。備份：%s" % (len(do), local))
    return 0


def undo(ui):
    last = read_json(LAST, None)
    if not last:
        raise SystemExit("沒有可以還原的紀錄。")
    b = read_json(BACKUP / last["file"], None)
    now = remote(READ, {"uid": b["uid"]})["v"]
    if sha(now) != last["after"]:
        raise SystemExit("寫入之後網站上的客戶資料又有修改，整份還原會蓋掉那些修改，所以沒有還原。備份在：%s" % (BACKUP / last["file"]))
    if ui.ask("要把網站的客戶資料還原到上次寫入之前嗎？(y/n)：").lower() != "y":
        return 0
    if not remote(WRITE, {"uid": b["uid"], "old": last["after"], "new": b["v"], "stamp": datetime.now().strftime("%Y%m%d_%H%M%S") + "_undo"})["ok"]:
        raise SystemExit("還原時資料剛好有變動，沒有還原。")
    LAST.unlink()
    ui.say("✅ 已還原。")
    return 0
