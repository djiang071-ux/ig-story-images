import csv
import os
import re
import sys
import tempfile
from pathlib import Path

import pytest

os.environ["AGENCY_DATA"] = tempfile.mkdtemp()
os.environ["AGENCY_WAIT"] = "0"
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import common  # noqa: E402
import fetch  # noqa: E402
import mock_site  # noqa: E402
import portal  # noqa: E402
import public  # noqa: E402
import tables  # noqa: E402

S = mock_site.S
portal.FIND_WAIT, portal.IDLE_WAIT = 5, 1500
SECRET = "秘密pw1"


class FakeUI:
    """代替坐在電腦前的人：看到問題就回答，或在瀏覽器裡點。"""

    def __init__(self, script):
        self.script, self.log, self.portal = script, [], None

    def say(self, m=""):
        self.log.append(m)

    def ask(self, prompt, secret=False, pump=None):
        self.log.append(prompt)
        for i, (rx, a) in enumerate(self.script):
            if re.search(rx, prompt):
                if isinstance(a, list):
                    a = a.pop(0)
                if callable(a):
                    a = a() or ""
                if pump:
                    pump()
                return a
        raise AssertionError("沒準備答案：" + prompt)


LOGIN = [("身分證", "A1"), ("密碼（輸入", SECRET), ("驗證碼", "7788")]


@pytest.fixture(scope="module")
def site():
    s, url = mock_site.start()
    yield url
    s.shutdown()


@pytest.fixture(autouse=True)
def reset():
    S.update(popup=False, banner=True, kick_after=None, wrong=False, drop_menu=False, tabs=False, gone=False, rate=2404, stamp=0)


def rows():
    return common.read_csv(tables.PERF / "保單績效_最新.csv")


@pytest.fixture(scope="module")
def taught(site):
    S.update(popup=False, banner=True)
    return teach(site)


def teach(site):
    with portal.Portal(None, headless=True) as p:
        fr = lambda: p.cur().frame(name="main") or p.cur()  # noqa: E731

        def to_list():
            p.cur().click("text=關閉")
            p.cur().click("text=保單服務")
            fr().wait_for_selector("select")
            fr().select_option("select", label="有效契約")
            fr().click("input[type=submit]")
            fr().wait_for_selector("table")

        def to_detail():
            fr().click("table a >> nth=1")
            p.settle()
        p.ui = FakeUI([("^好了按", lambda: p.cur().click("text=經代人員")), ("^到了按", [to_list, to_detail]),
                       ("取個名字", "清單"), ("每一張", "y"), ("其他頁面", "n")] + LOGIN)
        p.teach("測試人壽", site + "/login")
        return p.ui


def perf(script=LOGIN):
    ui = FakeUI(script)
    return fetch.perf(ui, headless=True), "\n".join(map(str, ui.log))


def test_teach_and_run(taught):
    r = common.read_json(portal.ROUTES, {})["測試人壽"]
    assert [s.get("text") or s.get("label") for s in r["pages"][0]["steps"]] == ["關閉", "保單服務", "有效契約", "查詢"]
    assert r["pages"][0]["row"]["col"] == 1
    code, log = perf()
    assert code == 0, log
    got = rows()
    assert [x["保單號碼"] for x in got] == [p[0] for p in mock_site.POL]  # 兩頁五張、前面的 0 還在
    x = got[4]
    assert (x["商品名稱"], x["保單價值"], x["累積所繳保費"], x["生效日"]) == ("測試商品5", "550000", "500000", "2023-03-05")
    assert x["含息報酬率"] == "-3.25" and x["報酬率"] == ""  # 標的的 88% 不能混進來
    assert (tables.PERF / "每日" / common.today() / "測試人壽_標的明細.csv").exists()
    assert [(r["保單號碼"], r["單位數"]) for r in common.read_csv(tables.PERF / "標的明細_最新.csv")] == [(p[0], "12.5") for p in mock_site.POL]


def test_popup_detail_and_no_banner(taught):
    S.update(popup=True, banner=False)
    code, log = perf()
    assert code == 0, log
    assert len(rows()) == 5


def test_value_and_units_on_different_tabs(taught):
    S["tabs"] = True
    r = common.read_json(portal.ROUTES, {})
    r["測試人壽"]["pages"][0]["after"] = [{"kind": "click", "css": [], "tag": "a", "text": "投資標的"}]
    common.write_json(portal.ROUTES, r)
    code, log = perf()
    assert code == 0, log
    assert [x["累積所繳保費"] for x in rows()] == [str(p[2]) for p in mock_site.POL]
    assert [x["單位數"] for x in common.read_csv(tables.PERF / "標的明細_最新.csv")] == ["12.5"] * 5


@pytest.mark.parametrize("change,word", [({"wrong": True}, "張冠李戴"), ({"drop_menu": True}, "網站可能改版"),
                                         ({"kick_after": 6}, "❌|⏭️")], ids=["mixup", "changed", "kicked"])
def test_failures_keep_old_data(taught, change, word):
    if not rows():
        perf()
    before = rows()
    assert len(before) == 5
    S.update(change)
    code, log = perf()
    assert code == 1 and re.search(word, log), log
    assert rows() == before


def test_wrong_password_stops_after_two(taught):
    S["logins"].clear()
    code, log = perf([("身分證", "A1"), ("密碼（輸入", "bad"), ("驗證碼", "1"), ("手動完成", "s")])
    assert code == 1 and len(S["logins"]) == 2


def test_skip_company(taught):
    S["logins"].clear()
    code, log = perf([("身分證", "")])
    assert code == 1 and "跳過" in log and not S["logins"]


def test_secret_never_on_disk(taught):
    perf()
    hit = [p for p in common.DATA.rglob("*") if p.is_file() and SECRET.encode() in p.read_bytes()]
    assert not hit


def test_true_name():
    assert public.true_name("壽險 - 某某人壽", ["甲乙人壽安心終身壽險(定期給付型)\n第一條"]) == "甲乙人壽安心終身壽險(定期給付型)"
    assert public.true_name("安心終身壽險(XX)", ["甲乙人壽安心終身壽險\n第一條"]) == "安心終身壽險(XX)"


def test_docs(site):
    public.add_source("測試人壽", site + "/pub")

    def go():
        ui = FakeUI([])
        code = fetch.docs(ui)
        return code, (common.DATA / "報告_費率條款.md").read_text("utf-8")
    code, rep = go()
    assert code == 0 and "檢查 4 份" in rep and rep.count("🆕") == 4 and "請人工看" in rep, rep
    f = list((public.DOCS / "測試人壽" / "費率表").glob("測試商品1*.csv"))[0]
    assert [r["費率"] for r in csv.DictReader(open(f, encoding="utf-8-sig"))] == ["2404", "2300", "2500", "2400"]
    S["stamp"] = 9  # 只有產檔資訊不同，內容一樣，不算改版
    assert "沒有變動" in go()[1]
    S.update(rate=2410, gone=True)
    code, rep = go()
    assert code == 1 and "費率變動 1 格，例：6 年期 男性 15 歲 2404 → 2410" in rep and "可能停售" in rep, rep
    assert list((public.DOCS / "測試人壽" / "費率表" / "舊版").glob("*.pdf"))


def test_import(tmp_path):
    (tmp_path / "甲").mkdir()
    (tmp_path / "甲" / "a.json").write_text('{"name":"好險","src":{"費率":"https://a.tw/x?id=1","圖":"https://a.tw/y.png"},"l":["條款 https://a.tw/t.pdf"]}', "utf-8")
    assert public.import_json(tmp_path) == 2


@pytest.mark.parametrize("raw,want", [("NT$ 1,234.50", "1234.50"), ("(12.3%)", "-12.3"), ("-5%", "-5"), ("USD 1,000", "1000"),
                                      ("1,000 USD", "1000"), ("--", ""), ("詳見說明", "詳見說明"), ("0.00%", "0.00"), ("12,345元", "12345")])
def test_num(raw, want):
    assert tables.clean_num(raw) == want


@pytest.mark.parametrize("lab,want", [("報酬率(含息)", "含息報酬率"), ("報酬率（不含息）", "報酬率"), ("帳戶價值(TWD)", "保單價值"),
                                      ("年化報酬率", None), ("商品代號", None), ("保單號碼：", "保單號碼")])
def test_field(lab, want):
    assert tables.field_of(lab) == want


def test_rates_refuse_ambiguous():
    _, bad = public.parse_rates(["繳費年期：6 年\n年齡 男性 女性\n15 10 20\n16 11 21\n計畫二\n年齡 男性 女性\n15 30 40\n16 31 41"])
    assert bad
    _, bad = public.parse_rates(["繳費年期：6 年\n年齡 男性 女性\n15 10 20\n17 11 21"])
    assert "缺 16 歲" in bad[0]
    ok, bad = public.parse_rates(["10年期 20年期\n年齡 男性 女性 男性 女性\n15 10 20 30 40"])
    assert not bad and [r[:4] for r in ok] == [["10", "男", 15, "10"], ["10", "女", 15, "20"], ["20", "男", 15, "30"], ["20", "女", 15, "40"]]


def test_schedule(tmp_path, monkeypatch):
    import plistlib
    monkeypatch.setattr(fetch, "agents", lambda: tmp_path)
    fetch.schedule(FakeUI([]), "08:05", "10:40", load=False)
    j = plistlib.loads((tmp_path / "com.agencyfetch.perf.plist").read_bytes())
    assert len(j["StartCalendarInterval"]) == 5 and j["StartCalendarInterval"][0]["Hour"] == 8
    with pytest.raises(SystemExit):
        fetch.hm("25:00")
