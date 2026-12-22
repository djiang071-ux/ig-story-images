import json
import os
import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path

import pytest

os.environ.setdefault("AGENCY_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(Path(__file__).parent.parent)]
import common  # noqa: E402
import site_sync as ss  # noqa: E402
from tables import OUT, PERF  # noqa: E402

T = date.today().isoformat()


class UI:
    def __init__(self, ans="y", hook=None):
        self.ans, self.hook, self.log = ans, hook, ""

    def say(self, m=""):
        self.log += m + "\n"

    def ask(self, p):
        if self.hook:
            self.hook()
        return self.ans


def row(no="A1", v="1100", **k):
    return dict({c: "" for c in OUT}, 公司="第一金人壽", 保單號碼=no, 保單價值=v, 解約金="1000", 擷取時間=T + " 09:10", **k)


def crm(**k):
    return {"loanLine": 85, "clients": [{"id": "t1", "name": "測試", "policies": [
        dict({"pid": "p", "no": "A-1", "company": "第一金", "paid": "900", "funds": [{"n": "x", "u": "5"}]}, **k)]}]}


def pol(c):
    return c["clients"][0]["policies"][0]


@pytest.fixture
def host(tmp_path, monkeypatch):
    """假主機：假的 ssh 會真的用 shell 執行指令，連引號都測得到。"""
    (tmp_path / "bin").mkdir()
    f = tmp_path / "bin" / "ssh"
    f.write_text('#!/bin/sh\nfor a; do last="$a"; done\nHOME="%s" exec sh -c "$last"\n' % tmp_path)
    f.chmod(0o755)
    monkeypatch.setenv("PATH", "%s:%s" % (tmp_path / "bin", os.environ["PATH"]))
    env = tmp_path / "cloud.env"
    env.write_text('export CLOUD_HOST="192.0.2.1"\nCLOUD_KEY=$HOME/.ssh/k\n')
    monkeypatch.setattr(ss, "ENV", env)
    (tmp_path / "wealth-app").mkdir()
    db = sqlite3.connect(tmp_path / "wealth-app" / "app.db", isolation_level=None)
    db.execute("create table kv(uid int,k text,v text,updated int,primary key(uid,k))")
    db.execute("create table users(id int,name text)")
    db.execute("insert into users values(1,'老闆')")
    db.execute("insert into kv values(1,'crm',?,1),(2,'crm','{\"clients\":[]}',1)", (json.dumps(crm(), ensure_ascii=False),))
    common.write_csv(PERF / "保單績效_最新.csv", OUT, [[row()[c] for c in OUT]])

    def get(uid=1):
        return db.execute("select v from kv where uid=? and k='crm'", (uid,)).fetchone()[0]
    return db, get, tmp_path


def test_write_and_undo(host):
    db, get, home = host
    before = get()
    ui = UI()
    assert ss.sync(ui) == 0 and "核對一致" in ui.log and "老闆" in ui.log
    want = json.loads(before)
    pol(want)["vals"] = [{"date": T, "v": "1100", "cv": "1000", "src": ss.mark(T, "1100", "1000")}]
    assert json.loads(get()) == want  # 其他欄位完全沒動
    assert get(2) == '{"clients":[]}'
    b = list((home / "backup/agency_fetch").iterdir())
    assert b[0].read_text("utf-8") == before and oct(b[0].stat().st_mode)[-3:] == "600"
    ui = UI()
    ss.sync(ui)
    assert "不用更新" in ui.log  # 重跑不會重複
    ss.undo(UI())
    assert json.loads(get()) == json.loads(before)


def test_no_means_no(host):
    before = host[1]()
    ss.sync(UI("n"))
    assert host[1]() == before


def test_concurrent_edit_not_overwritten(host):
    db, get, _ = host
    ui = UI(hook=lambda: db.execute("update kv set v='{\"clients\":[1]}' where uid=1"))
    assert ss.sync(ui) == 1 and get() == '{"clients":[1]}'


def test_undo_refuses_after_edit(host):
    db, get, _ = host
    ss.sync(UI())
    db.execute("update kv set v='{\"clients\":[2]}' where uid=1")
    with pytest.raises(SystemExit):
        ss.undo(UI())
    assert get() == '{"clients":[2]}'


@pytest.mark.parametrize("k,r,word", [
    ({"company": "元大人壽"}, row(), "公司"), ({"cur": "美元"}, row(), "幣別"), ({"cur": "美元"}, row(幣別="新臺幣"), "幣別"),
    ({"vals": [{"date": "2026-01-01", "v": "500"}]}, row(), "30%"), ({}, row(v=""), "沒有讀到"),
    ({"vals": [{"date": T, "v": "1050"}]}, row(), "手動"), ({}, row(評價日="2999-01-01"), "未來")])
def test_needs_human(k, r, word):
    c = crm(**k)
    old = json.dumps(c)
    do, check, _ = ss.plan(c, [r])
    assert not do and word in check[0] and json.dumps(c) == old


def auto(d, v):
    return {"date": d, "v": v, "cv": "", "src": ss.mark(d, v, "")}


def test_hand_edited_auto_record_is_kept():
    e = dict(auto("2026-12-05", "1000"), v="1005")  # 使用者在網站上改過
    c = crm(vals=[e])
    ss.plan(c, [dict(row(評價日="2026-12-20"), 擷取時間="2026-12-21 09:10")], date(2026, 12, 21))
    assert e in pol(c)["vals"] and len(pol(c)["vals"]) == 2


def test_rules():
    c = crm(cur="美元", vals=[auto("2026-12-01", "1000"), {"date": "2026-12-02", "v": "1010"}, auto("2026-11-30", "990")])
    do, _, _ = ss.plan(c, [dict(row(幣別="USD", 評價日="2026-12-20"), 擷取時間="2026-12-21 09:10")], date(2026, 12, 21))
    assert do and [e["date"] for e in pol(c)["vals"]] == ["2026-12-02", "2026-11-30", "2026-12-20"]
    assert ss.plan(crm(), [row("ZZ")])[2] and not ss.plan(crm(), [dict(row(), 擷取時間="2020-01-01 09:00")])[0]
    c = crm()
    c["clients"].append(json.loads(json.dumps(c["clients"][0])))
    assert "同號碼" in ss.plan(c, [row()])[1][0]
