#!/usr/bin/env python3
"""保單績效／費率表／條款 自動抓取。直接執行會出現選單。"""
import argparse
import fcntl
import os
import plistlib
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, Terminal, init_dirs, notify, read_json, safe_name  # noqa: E402

HERE = Path(__file__).resolve().parent
LABELS = {"perf": "com.agencyfetch.perf", "docs": "com.agencyfetch.docs"}


def perf(ui, only=None, headless=False):
    """逐家登入、讀保單績效。一家失敗不影響其他家，也不會洗掉舊資料。"""
    import tables
    from portal import ROUTES, NeedLogin, Portal
    routes = read_json(ROUTES, {})
    if only:
        routes = {k: v for k, v in routes.items() if k == only}
    if not routes:
        ui.say("還沒有教過任何一家經代區，請先選「2 新增／重教一家」。")
        return 1
    out, fail = [], []
    for name, r in routes.items():
        ui.say("\n━━ %s ━━" % name)
        try:
            with Portal(ui, headless) as p:
                try:
                    p.login(name, r)
                    lines = tables.save(p.collect(name, r))
                    out.append(("✅ " + name, lines))
                    ui.say("  ✅ " + lines[0])
                except NeedLogin as e:
                    fail.append(name)
                    out.append(("⏭️ " + name, ["這次沒讀到：%s（舊資料保留）" % e]))
                    ui.say("  ⏭️ %s" % e)
                except Exception as e:  # noqa: BLE001
                    fail.append(name)
                    out.append(("❌ " + name, [str(e).splitlines()[0][:200], p.debug_shot(name)]))
                    ui.say("  ❌ " + str(e).splitlines()[0][:200])
        except Exception as e:  # noqa: BLE001 - Chrome 開不起來
            fail.append(name)
            out.append(("❌ " + name, ["Chrome 開不起來：" + str(e).splitlines()[0][:200]]))
            ui.say("  ❌ Chrome 開不起來：" + str(e).splitlines()[0][:200])
    path = tables.report("經代區保單績效", out, "報告_保單績效.md")
    msg = "保單績效：成功 %d 家%s" % (len(out) - len(fail), "，沒讀到：" + "、".join(fail) if fail else "")
    ui.say("\n%s\n總表：%s\n報告：%s" % (msg, tables.PERF / "保單績效_最新.xlsx", path))
    notify(msg)
    import site_sync
    if len(fail) < len(out) and site_sync.available():
        ui.say("\n━━ 值得墉有網站 ━━")
        try:
            site_sync.sync(ui)
        except (Exception, SystemExit) as e:  # noqa: BLE001 - 網站寫不進去，抓到的資料還是有存
            ui.say("⚠️ 沒有寫進網站：%s" % str(e)[:300])
    return 1 if fail else 0


def docs(ui, only=None):
    import public
    import tables
    if not read_json(public.SOURCES, {}):
        ui.say("還沒有設定官網來源，請先選「4 新增官網網址」。")
        return 1
    out = public.run(ui, only)
    path = tables.report("費率表與條款", out, "報告_費率條款.md")
    flat = [x for _, ls in out for x in ls]
    bad, chg = sum(x.startswith("❌") for x in flat), sum(x[:1] in "🔄🆕" for x in flat)
    for c, ls in out:
        ui.say("%s：%s" % (c, ls[0]))
    msg = "費率條款：%d 份新增或改版%s" % (chg, "，%d 份失敗" % bad if bad else "")
    ui.say("\n%s\n報告：%s" % (msg, path))
    if chg or bad:
        notify(msg)
    return 1 if bad else 0


def teach(ui, name, url, headless=False):
    from portal import Portal
    name = safe_name(name)
    if not re.match(r"https?://", url):
        raise SystemExit("網址要以 https:// 開頭")
    with Portal(ui, headless) as p:
        p.teach(name, url)


def status(ui):
    import public
    from portal import ROUTES
    r, s = read_json(ROUTES, {}), read_json(public.SOURCES, {})
    ui.say("資料夾：%s" % DATA)
    ui.say("經代區（%d 家）：%s" % (len(r), "、".join(r) or "還沒設定"))
    ui.say("官網來源（%d 家）：%s" % (len(s), "、".join(
        "%s %d頁/%d檔" % (k, len(v["pages"]), len(v["files"])) for k, v in s.items()) or "還沒設定"))
    for f in ("報告_保單績效.md", "報告_費率條款.md"):
        p = DATA / f
        ui.say("%s：%s" % (f, p.read_text("utf-8").splitlines()[0].split("　")[-1] if p.exists() else "還沒跑過"))
    for k, lab in LABELS.items():
        ui.say("排程 %s：%s" % (k, "已設定" if (agents() / (lab + ".plist")).exists() else "未設定"))


def agents():
    return Path.home() / "Library" / "LaunchAgents"


def hm(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s)
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise SystemExit("時間格式要像 09:10")
    return int(m.group(1)), int(m.group(2))


def schedule(ui, perf_at="09:10", docs_at="10:40", load=True):
    """績效：平日打開終端機視窗等你輸入密碼。費率條款：每週一在背景跑，不用理它。"""
    py, (ph, pm), (dh, dm) = sys.executable, hm(perf_at), hm(docs_at)
    cmd = DATA / "設定" / "抓保單績效.command"
    cmd.parent.mkdir(parents=True, exist_ok=True)
    cmd.write_text("#!/bin/zsh\n%s %s perf\necho\nread '?按 Enter 關閉'\n" % (
        shlex.quote(py), shlex.quote(str(HERE / "fetch.py"))), "utf-8")
    os.chmod(cmd, 0o700)
    log = str(DATA / "設定" / "費率條款.log")
    jobs = {
        "perf": {"ProgramArguments": ["/usr/bin/open", "-a", "Terminal", str(cmd)],
                 "StartCalendarInterval": [{"Weekday": d, "Hour": ph, "Minute": pm} for d in range(1, 6)]},
        "docs": {"ProgramArguments": [py, str(HERE / "fetch.py"), "docs"],
                 "StartCalendarInterval": [{"Weekday": 1, "Hour": dh, "Minute": dm}],
                 "StandardOutPath": log, "StandardErrorPath": log},
    }
    agents().mkdir(parents=True, exist_ok=True)
    for k, j in jobs.items():
        p = agents() / (LABELS[k] + ".plist")
        p.write_bytes(plistlib.dumps(dict(j, Label=LABELS[k])))
        if load:
            dom = "gui/%d" % os.getuid()
            subprocess.run(["launchctl", "bootout", dom + "/" + LABELS[k]], capture_output=True)
            r = subprocess.run(["launchctl", "bootstrap", dom, str(p)], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("排程沒有設定成功：" + r.stderr.strip())
    ui.say("✅ 平日 %s 會跳出終端機請你輸入密碼、抓保單績效；每週一 %s 背景檢查費率表和條款。" % (perf_at, docs_at))


def unschedule(ui):
    for lab in LABELS.values():
        subprocess.run(["launchctl", "bootout", "gui/%d/%s" % (os.getuid(), lab)], capture_output=True)
        p = agents() / (lab + ".plist")
        if p.exists():
            p.unlink()
    ui.say("✅ 已取消這兩個排程（其他排程沒有動）。")


def menu(ui):
    from public import add_source, import_json
    while True:
        ui.say("\n1 抓保單績效（會請你輸入密碼）\n2 新增／重教一家經代區\n3 抓費率表和條款"
               "\n4 新增官網網址\n5 從現有商品資料匯入網址\n6 設定固定排程\n7 看目前狀況\n8 把績效寫進值得墉有網站\n9 還原上一次寫進網站的內容\n0 離開")
        a = ui.ask("請選：")
        try:
            if a == "1":
                perf(ui)
            elif a == "2":
                teach(ui, ui.ask("保險公司名稱："), ui.ask("經代區登入網址："))
            elif a == "3":
                docs(ui)
            elif a == "4":
                add_source(safe_name(ui.ask("保險公司名稱：")), ui.ask("商品列表頁或 PDF 網址："))
                ui.say("✅ 已加入")
            elif a == "5":
                ui.say("✅ 匯入 %d 個網址" % import_json(ui.ask("資料夾（直接按 Enter＝~/wealth-app/medrate/out）：") or "~/wealth-app/medrate/out"))
            elif a == "6":
                schedule(ui, ui.ask("保單績效幾點跑（直接按 Enter＝09:10）：") or "09:10")
            elif a == "7":
                status(ui)
            elif a in ("8", "9"):
                import site_sync
                (site_sync.sync if a == "8" else site_sync.undo)(ui)
            elif a == "0":
                return
        except SystemExit as e:
            ui.say("⚠️ %s" % e)
        except Exception as e:  # noqa: BLE001
            ui.say("⚠️ " + str(e).splitlines()[0][:300])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    for c in ("perf", "docs"):
        sub.add_parser(c).add_argument("company", nargs="?")
    p = sub.add_parser("teach")
    p.add_argument("company")
    p.add_argument("url")
    p = sub.add_parser("add")
    p.add_argument("company")
    p.add_argument("url")
    sub.add_parser("import").add_argument("folder")
    p = sub.add_parser("schedule")
    p.add_argument("--perf", default="09:10")
    p.add_argument("--docs", default="10:40")
    sub.add_parser("unschedule")
    sub.add_parser("status")
    sub.add_parser("site")
    sub.add_parser("site-undo")
    a = ap.parse_args()
    init_dirs()
    ui = Terminal()
    lock = open(DATA / ".lock", "w")  # 同一時間只跑一份
    if a.cmd in (None, "perf", "docs", "teach", "site", "site-undo"):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            notify("上一次還沒跑完，這次先不跑")
            raise SystemExit("另一個視窗正在跑，請先等它結束。")
    if a.cmd is None:
        return menu(ui)
    if a.cmd == "perf":
        return perf(ui, a.company)
    if a.cmd == "docs":
        return docs(ui, a.company)
    if a.cmd == "teach":
        return teach(ui, a.company, a.url)
    if a.cmd == "schedule":
        return schedule(ui, a.perf, a.docs)
    if a.cmd == "unschedule":
        return unschedule(ui)
    if a.cmd == "status":
        return status(ui)
    if a.cmd in ("site", "site-undo"):
        import site_sync
        return (site_sync.sync if a.cmd == "site" else site_sync.undo)(ui)
    from public import add_source, import_json
    if a.cmd == "add":
        add_source(safe_name(a.company), a.url)
        ui.say("✅ 已加入")
    else:
        ui.say("✅ 匯入 %d 個網址" % import_json(a.folder))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("\n已中斷。")
