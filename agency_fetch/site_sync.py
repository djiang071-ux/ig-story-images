"""把抓到的績效寫進「值得墉有」網站已經有的保單（用保單號碼對應）。

1. 保單價值、解約金 → 保單價值紀錄（vals）
2. 投資標的單位數、累積已繳、基準日 → 單位數模式（funds[].u、paid、uDate），規則跟網站的「貼上帶入」相同
不新增客戶、保單或標的。寫之前先給你看、先備份，寫完再讀回來核對。
主機位置和金鑰讀 Mac 上原本的 cloud.env，程式裡不寫。
"""
import difflib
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
NAMES = DATA / "設定" / "標的對照.json"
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


def index(crm):
    idx = {}
    for c in crm.get("clients") or []:
        for x in c.get("policies") or []:
            if norm_no(x.get("no")):
                idx.setdefault(norm_no(x["no"]), []).append((c, x))
    return idx


def match(idx, r, today):
    """這一列對到網站哪張保單。回傳 (種類, 說明, 客戶保單, 抓取日)，種類：ok／old／missing／check"""
    no = r["保單號碼"]
    tag = "%s %s" % (r["公司"], no)
    try:
        got = datetime.strptime(r["擷取時間"][:10], "%Y-%m-%d").date()
    except ValueError:
        return "old", tag, None, None
    if today - got > timedelta(days=FRESH_DAYS):
        return "old", tag, None, got  # 這次沒讀到的公司，不拿舊資料去寫
    hit = idx.get(norm_no(no), [])
    if not hit:
        return "missing", "%s %s" % (tag, r["商品名稱"]), None, got
    if len(hit) > 1:
        return "check", "%s：網站上有 %d 張同號碼的保單" % (tag, len(hit)), None, got
    c, x = hit[0]
    who = "%s %s" % (c.get("name") or "（沒有姓名）", tag)
    a, b = short(x.get("company")), short(r["公司"])
    if a and b and a not in b and b not in a:
        return "check", "%s：網站上寫的公司是 %s" % (who, x["company"]), None, got
    site_cur, cur = norm_cur(x.get("cur")) or "台幣", norm_cur(r["幣別"])
    if (cur and cur != site_cur) or (not cur and site_cur != "台幣"):
        return "check", "%s：幣別對不上（網站 %s、經代區 %s）" % (who, site_cur, cur or "沒寫"), None, got
    return "ok", who, x, got


def plan(crm, rows, today=None):
    """保單價值紀錄。直接改 crm，回傳 (要寫的, 要人工看的, 網站沒有的)。"""
    today = today or date.today()
    idx = index(crm)
    do, check, missing = [], [], []
    for r in rows:
        v, cv = num(r["保單價值"]), num(r["解約金"])
        kind, who, x, got = match(idx, r, today)
        if kind != "ok":
            {"missing": missing, "check": check}.get(kind, []).append(who)
            continue
        if v <= 0:
            check.append("%s：沒有讀到保單價值" % who)
            continue
        site_cur = norm_cur(x.get("cur")) or "台幣"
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


# ---------- 單位數 ----------
CCY = r"美元|美金|USD|澳幣|澳元|AUD|歐元|EUR|日圓|日幣|JPY|人民幣|CNY|南非幣|ZAR|港幣|HKD|紐幣|NZD|英鎊|GBP|加幣|CAD|新?[台臺]幣|TWD"
WORDS = r"避險|月配|季配|年配|半年配|月收|累積|不配息|配息|穩定月收|總收益|反向|正2|正向"


def fund_key(n):
    n = re.sub(r"[(（][^()（）]*(風險|本金|保證|配息來源|非投資等級)[^()（）]*[)）]", "", n or "")  # 警語
    n = n.translate(str.maketrans({chr(0xFF01 + i): chr(0x21 + i) for i in range(94)})).replace("臺", "台").upper()
    return re.sub(r"[\s()\[\]【】\-－_・.,，、:：/|｜*＊]|基金", "", n).replace("新台幣", "台幣")


def fund_class(n):
    """級別特徵：英數字、幣別、配息方式。這些不同就是不同的基金，不能靠名稱很像就配對。"""
    k = fund_key(n)
    ccy = {norm_cur(c) for c in re.findall(CCY, k)} - {"台幣"}
    rest = re.sub(CCY, "", k)
    return ccy, set(re.findall(WORDS, rest)) - {"配息"}, sorted(re.findall(r"[A-Z0-9]+", rest))


def pair_funds(company, names, funds, maps):
    """經代區標的名稱 → 網站 funds 的位置。確定的才配，一檔只能配一檔。"""
    out, used = {}, set()

    def take(n, c):
        c = [i for i in c if i not in used]
        if len(c) == 1:
            out[n] = c[0]
            used.add(c[0])

    for n in names:  # 你確認過的對照優先
        m = maps.get(company + "|" + fund_key(n))
        if m:
            take(n, [i for i, f in enumerate(funds) if (f.get("c") or f.get("n")) == m])
    for n in names:
        if n not in out:
            take(n, [i for i, f in enumerate(funds) if fund_key(f.get("n")) == fund_key(n)])
    for n in names:
        if n not in out:
            take(n, [i for i, f in enumerate(funds) if fund_class(f.get("n")) == fund_class(n) and difflib.SequenceMatcher(
                None, fund_key(f.get("n")), fund_key(n)).ratio() >= 0.85])
    return out


def group(holds):
    g = {}
    for h in holds:
        hs = g.setdefault((h["公司"], norm_no(h["保單號碼"])), [])
        same = [o for o in hs if o["標的名稱"] == h["標的名稱"] and num(o["單位數"]) == num(h["單位數"])]
        if not same:
            hs.append(h)
        elif not num(same[0]["現值"]):  # 同一檔在兩個分頁都出現：留有現值的那筆
            hs[hs.index(same[0])] = h
    return g


def plan_units(crm, rows, holds, maps, switch=False, today=None):
    """單位數。每張保單的標的要全部對得上才寫，不會只寫一半。
    回傳 (要寫的, 要改成單位數模式的, 要人工看的)；switch=False 時第二種只列出、不改。"""
    today = today or date.today()
    idx, g = index(crm), group(holds)
    do, sw, check = [], [], []
    for r in rows:
        kind, who, x, got = match(idx, r, today)
        if kind != "ok":
            continue  # plan() 已經列過原因
        hs, funds, on = g.get((r["公司"], norm_no(r["保單號碼"])), []), x.get("funds") or [], str(x.get("um") or "") == "1"
        hs = [h for h in hs if h["擷取時間"][:10] == got.isoformat()]
        if not hs:
            if on:
                check.append("%s：這次沒有讀到標的單位數，網站維持原樣" % who)
            continue
        names = [h["標的名稱"] for h in hs]
        if len(set(names)) != len(names):
            check.append("%s：同一檔標的出現兩個單位數，不知道要用哪個" % who)
            continue
        if not funds:
            check.append("%s：網站上這張保單還沒有標的，請先在網站選好標的" % who)
            continue
        pm = pair_funds(r["公司"], names, funds, maps)
        lost = [n for n in names if n not in pm]
        if lost:
            check.append("%s：這些標的跟網站對不起來：%s" % (who, "、".join(lost)))
            continue
        gone = [f.get("n") or "?" for i, f in enumerate(funds) if i not in pm.values() and (num(f.get("u")) or not on)]
        if gone:
            check.append("%s：網站有、經代區沒有的標的：%s（可能已轉出，請在網站調整）" % (who, "、".join(gone)))
            continue
        # 現值加總要等於保單價值，才能證明標的有讀齊
        cur, pv = norm_cur(x.get("cur")) or "台幣", num(r["保單價值"])
        vc = {norm_cur(h["現值幣別"]) for h in hs}
        proven = False
        if pv and all(num(h["現值"]) for h in hs) and vc <= {"", cur}:
            proven = abs(sum(num(h["現值"]) for h in hs) / pv - 1) <= 0.02
            if not proven and vc == {cur}:
                check.append("%s：標的現值加起來和保單價值差超過 2%%，可能沒讀齊" % who)
                continue
        paid, old_paid, d = num(r["累積所繳保費"]), num(x.get("paid")), got.isoformat()
        if on and (x.get("uDate") or "") > d:
            continue  # 網站上的比較新
        diff = [(h, funds[pm[h["標的名稱"]]]) for h in hs if num(funds[pm[h["標的名稱"]]].get("u")) != num(h["單位數"])]
        if on and not diff and (not paid or paid == old_paid):
            continue  # 一樣就不動
        if on and diff and x.get("uDate") == d:
            check.append("%s：網站今天已經填過單位數，但和經代區不同，沒有改" % who)
            continue
        if paid and old_paid and paid < old_paid:
            check.append("%s：累積已繳變少（%s → %s），請確認" % (who, fmt(old_paid), fmt(paid)))
            continue
        if not on and not paid:
            check.append("%s：沒有讀到累積已繳，不能改成單位數模式" % who)
            continue
        big = [h["標的名稱"] for h, f in diff if num(f.get("u")) and abs(num(h["單位數"]) / num(f["u"]) - 1) > JUMP]
        if big and not proven:
            check.append("%s：單位數變動超過 30%%：%s，請確認" % (who, "、".join(big)))
            continue
        msg = "%s：%s" % (who, "；".join("%s %s → %s" % (h["標的名稱"], f.get("u") or "沒填", h["單位數"]) for h, f in diff) or "單位數不變")
        if paid and paid != old_paid:
            msg += "；累積已繳 %s → %s" % (fmt(old_paid) if old_paid else "沒填", fmt(paid))
        msg += "" if proven else "　※沒有現值可以核對"
        (do if on or switch else sw).append(msg)
        if on or switch:
            for h, f in diff:
                f["u"] = h["單位數"]
            if paid:
                x["paid"] = fmt(paid)
            x["um"], x["uDate"] = 1, d
    return do, sw, check


def learn_names(ui, crm, rows, holds, maps, today=None):
    """名稱對不起來的標的，請使用者指認一次，之後就記住。"""
    idx, g, asked = index(crm), group(holds), set()
    for r in rows:
        kind, who, x, got = match(idx, r, today or date.today())
        funds = (x or {}).get("funds") or []
        if kind != "ok" or not funds:
            continue
        names = list(dict.fromkeys(h["標的名稱"] for h in g.get((r["公司"], norm_no(r["保單號碼"])), [])))
        for n in names:
            pm, key = pair_funds(r["公司"], names, funds, maps), r["公司"] + "|" + fund_key(n)
            left = [f for i, f in enumerate(funds) if i not in pm.values()]
            if n in pm or not left or key in asked:
                continue
            asked.add(key)
            ui.say("\n❓ %s\n   經代區寫的是「%s」，是網站上的哪一檔？（級別、幣別、配息方式都要一樣）" % (who, n))
            for i, f in enumerate(left, 1):
                ui.say("   %d. %s" % (i, f.get("n")))
            a = ui.ask("   輸入號碼，都不是就直接按 Enter：")
            if a.isdigit() and 1 <= int(a) <= len(left):
                f = left[int(a) - 1]
                maps[key] = f.get("c") or f.get("n")
                write_json(NAMES, maps)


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
    holds, maps = read_csv(PERF / "標的明細_最新.csv"), read_json(NAMES, {})
    learn_names(ui, crm, rows, holds, maps)
    do, check, missing = plan(crm, rows)
    units, sw, check_u = plan_units(crm, rows, holds, maps)
    show(ui, "✅ 保單價值，要寫進網站", do)
    show(ui, "✅ 單位數，要寫進網站", units)
    show(ui, "👀 沒有寫，請你看一下", check + check_u)
    show(ui, "➖ 網站上找不到這個保單號碼，沒有寫", missing)
    if sw:
        show(ui, "🔁 這些保單在網站上是用「買進金額」算的，可以改成用單位數算", sw)
        if ui.ask("要改成單位數模式嗎？報酬率的算法會跟著變，原本填的買進資料會保留。(y/n)：").lower() == "y":
            units += plan_units(crm, rows, holds, maps, switch=True)[0]
    do += units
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
