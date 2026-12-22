import json
from datetime import date

import pytest
from test_site import T, UI, crm, host, pol, row  # noqa: F401

import common
import site_sync as ss
import tables
from tables import HOLD_OUT, OUT, PERF

A, B = "安聯台灣大壩基金-A類型-新臺幣", "安聯收益成長基金-AMg7月收總收益類股(美元)"


def hold(n, u, v="", vc="", no="A1"):
    return dict(zip(HOLD_OUT, ["第一金人壽", no, n, u, v, vc, T + " 09:10"]))


def site(um=1, a="400", b="5000", **k):
    return crm(um=um, uDate="2026-01-01", paid="900", funds=[{"n": A, "c": "X1", "u": a, "buy": "20"}, {"n": B, "c": "X2", "u": b}], **k)


R = row(累積所繳保費="1000")
GOOD = [hold(A, "401.9249", "500", "台幣"), hold(B, "5711.1952", "600", "台幣")]


def units(c, holds, r=R, maps=None, switch=False):
    return ss.plan_units(c, [r], holds, maps or {}, switch)


def test_update():
    c = site()
    do, sw, check = units(c, GOOD)
    p = pol(c)
    assert len(do) == 1 and not sw and not check
    assert [f["u"] for f in p["funds"]] == ["401.9249", "5711.1952"]  # 小數完整保留
    assert (p["paid"], p["um"], p["uDate"], p["funds"][0]["buy"], p["funds"][0]["c"]) == ("1000", 1, T, "20", "X1")
    assert units(c, GOOD) == ([], [], [])  # 重跑不重複


def test_same_fund_on_two_tabs_counts_once():
    c = site()
    do, _, check = units(c, [hold(A, "401.9249")] + GOOD)
    assert do and not check and "沒有現值" not in do[0]


def test_switch_needs_consent():
    c = site(um=0)
    old = json.dumps(c)
    do, sw, check = units(c, GOOD)
    assert not do and len(sw) == 1 and json.dumps(c) == old
    assert units(c, GOOD, switch=True)[0] and pol(c)["um"] == 1


@pytest.mark.parametrize("holds,r,word", [
    ([GOOD[0], hold(B.replace("美元", "澳幣"), "5711", "600", "台幣")], R, "對不起來"),
    ([GOOD[0], hold(B.replace("AMg7", "AM"), "5711", "600", "台幣")], R, "對不起來"),
    ([GOOD[0], hold(B.replace("月收", "累積"), "5711", "600", "台幣")], R, "對不起來"),
    ([GOOD[0]], R, "已轉出"),
    (GOOD + [hold("別的基金", "3", "1", "台幣")], R, "別的基金"),
    (GOOD + [hold(A, "9", "1", "台幣")], R, "兩個單位數"),
    ([hold(A, "401", "500", "台幣"), hold(B, "5711", "100", "台幣")], R, "沒讀齊"),
    ([hold(A, "4000"), hold(B, "5000")], R, "30%"),
    (GOOD, row(累積所繳保費="800"), "變少"),
    ([], R, "沒有讀到標的"),
])
def test_refuses(holds, r, word):
    c = site()
    old = json.dumps(c)
    do, sw, check = units(c, holds, r)
    assert not do and not sw and word in check[0] and json.dumps(c) == old


def test_name_variants_match():
    c = site()
    warn = "(本基金有相當比重投資於非投資等級之高風險債券且基金之配息來源可能為本金)"
    hs = [hold("安聯台灣大壩基金－Ａ類型－新台幣", "401", "500", "台幣"), hold("安聯收益成長基金-AMg7月收總收益類股（美元）" + warn, "5711", "600", "台幣")]
    assert units(c, hs)[0]


def test_ask_once_and_remember():
    c, maps = site(), {}
    hs = [GOOD[0], hold("安聯收益成長AMG7美元", "5711", "600", "台幣")]
    assert units(c, hs)[2]
    ui = UI("1")
    ss.learn_names(ui, c, [R], hs, maps)
    assert "1. " + B in ui.log and "2. " not in ui.log  # 已經配好的不會再列出來
    assert units(c, hs, maps=maps)[0]
    ui = UI("1")
    ss.learn_names(ui, c, [R], hs, maps)
    assert ui.log == ""


def test_newer_or_same_day_hand_input_wins():
    c = site()
    pol(c)["uDate"] = "2999-01-01"
    assert units(c, GOOD) == ([], [], [])
    c = site()
    pol(c)["uDate"] = T
    assert "今天已經填過" in units(c, GOOD)[2][0]


@pytest.mark.parametrize("h,r,want", [
    (["標的名稱", "單位數", "單位淨值", "標的價值(台幣)"], ["甲基金", "1,234.56789", "10.1", "12,469"], [("甲基金", "1234.56789", "12469", "台幣")]),
    (["基金名稱", "幣別", "單位數", "參考現值"], ["甲", "美元", "5", "50"], [("甲", "5", "50", "美元")]),
    (["標的名稱", "交易日期", "單位數"], ["甲", "2026/1/1", "5"], []),  # 交易明細不是庫存
    (["標的名稱", "買入單位數", "累積單位數"], ["甲", "1", "2"], []),
    (["標的名稱", "單位數"], ["合計", "5"], []), (["標的名稱", "單位數"], ["甲", "0"], [])])
def test_hold_rows(h, r, want):
    assert tables.hold_rows(h, [r]) == want


def test_end_to_end(host):  # noqa: F811
    db, get, _ = host
    db.execute("update kv set v=? where uid=1", (json.dumps(site(um=0), ensure_ascii=False),))
    common.write_csv(PERF / "保單績效_最新.csv", OUT, [[R[c] for c in OUT]])
    common.write_csv(PERF / "標的明細_最新.csv", HOLD_OUT, [[h[c] for c in HOLD_OUT] for h in GOOD])
    ui = UI()
    assert ss.sync(ui) == 0 and "買進金額" in ui.log and "核對一致" in ui.log
    p = pol(json.loads(get()))
    assert p["um"] == 1 and p["funds"][1]["u"] == "5711.1952" and p["vals"][0]["v"] == "1100"
    ui = UI()
    ss.sync(ui)
    assert "不用更新" in ui.log


def test_save_keeps_other_companies():
    for co in ("甲人壽", "乙人壽"):
        c = tables.Collector(co)
        c.add("x", [[["保單號碼", "商品名稱"], ["Z1", "甲乙商品"]]])
        t = [["標的名稱", "單位數"], ["基金一", "1.5"]]
        c.add("x", [t, t], "Z1")  # 同一張表讀到兩次
        tables.save(c)
    got = [r for r in common.read_csv(PERF / "標的明細_最新.csv") if r["公司"] in ("甲人壽", "乙人壽")]
    assert [(r["公司"], r["單位數"]) for r in got] == [("甲人壽", "1.5"), ("乙人壽", "1.5")]
    assert date.today()
