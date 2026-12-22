"""把網頁表格整理成統一欄位、合併成總表、跟上次比對。"""
import re
from pathlib import Path

from common import DATA, now, read_csv, today, write_csv, write_text

PERF = DATA / "保單績效"

# 統一欄位 -> 各家可能的寫法（先完全相同，才看包含）
ALIAS = {
    "保單號碼": ["保單號碼", "保單編號", "契約號碼", "保單號"],
    "要保人": ["要保人姓名", "要保人"],
    "被保人": ["主被保險人", "被保險人姓名", "被保險人", "被保人"],
    "商品名稱": ["商品名稱", "險種名稱", "主約名稱", "保險商品", "商品", "險種"],
    "幣別": ["保單幣別", "計價幣別", "幣別"],
    "生效日": ["契約生效日", "保單生效日", "生效日期", "生效日", "契約始期", "投保始期"],
    "保單狀態": ["保單狀態", "契約狀態", "保單現況", "狀態"],
    "累積所繳保費": ["累積所繳保費", "累計所繳保費", "所繳保險費總額", "累積已繳保費", "累計已繳保費",
                 "已繳保費總額", "總繳保費", "累計投入本金", "累積投入本金", "投入本金", "投資成本"],
    "保單價值": ["保單帳戶價值", "保單價值準備金", "帳戶價值", "帳戶總值", "保單價值"],
    "解約金": ["解約金額", "可領解約金", "解約金"],
    "累積配息": ["累積配息", "累計配息", "累積撥回", "累計撥回", "累積收益分配", "已領配息"],
    "累積提領": ["累積提領", "累計提領", "累積部分提領", "累計部分提領"],
    "含息報酬率": ["含息報酬率", "含息投資報酬率", "含配息報酬率", "含撥回報酬率"],
    "報酬率": ["投資報酬率", "累積報酬率", "不含息報酬率", "報酬率"],
    "借款餘額": ["保單借款餘額", "保單借款本息", "借款餘額", "保單借款", "貸款餘額"],
    "評價日": ["淨值評價日", "評價日期", "評價日", "資料日期", "淨值日期", "基準日"],
}
FIELDS = list(ALIAS)
NUMERIC = {"累積所繳保費", "保單價值", "解約金", "累積配息", "累積提領", "含息報酬率", "報酬率", "借款餘額"}
DATES = {"生效日", "評價日"}
HOLD_KEY = re.compile(r"標的|基金名稱|子帳戶")
OUT = ["公司"] + FIELDS + ["擷取時間"]


HOLD_OUT = ["公司", "保單號碼", "標的名稱", "單位數", "現值", "現值幣別", "擷取時間"]
TRADE = re.compile(r"交易|異動|申購|贖回|買入|賣出|轉入|轉出|配息|撥回|投入日|扣款")


def _norm(s):
    s = re.sub(r"[\(（\[【].*?[\)）\]】]", "", s or "")
    return re.sub(r"[\s:：*＊\-－/／▲▼↑↓]", "", s)


def field_of(label):
    full = re.sub(r"\s", "", label or "")
    if "報酬率" in full and len(full) <= 20:  # 先看括號裡有沒有寫含息，弄錯會誤導客戶
        if "不含" in full:
            return "報酬率"
        if re.search("含息|含配息|含撥回", full):
            return "含息報酬率"
        return "報酬率" if _norm(label) in ALIAS["報酬率"] else None
    n = _norm(label)
    if not n or len(n) > 14:
        return None
    for f, al in ALIAS.items():
        if n in al:
            return f
    best = [(len(a), f) for f, al in ALIAS.items() for a in al if len(a) >= 3 and n.endswith(a)]
    return max(best)[1] if best else None


def hold_rows(header, rows):
    """標的表格 → [(名稱, 單位數, 現值, 現值幣別)]。是交易明細、或看不出哪一欄是單位數，就回傳空的。"""
    n = [_norm(h) for h in header]
    if any(TRADE.search(x) for x in n):
        return []
    name = next((i for k in ("標的名稱", "投資標的名稱", "基金名稱", "投資標的", "子帳戶名稱") for i, x in enumerate(n) if x == k), None)
    unit = next((i for k in ("單位數", "持有單位數", "庫存單位數", "總單位數", "目前單位數") for i, x in enumerate(n) if x == k), None)
    if unit is None:
        c = [i for i, x in enumerate(n) if x.endswith("單位數")]
        unit = c[0] if len(c) == 1 else None
    if name is None or unit is None:
        return []
    twd = re.compile(r"台幣|臺幣|TWD|NTD", re.I)
    vals = [i for i, x in enumerate(n) if re.search(r"(標的價值|帳戶價值|現值|市值)$", x) or (twd.search(x) and "價值" in x)]
    vals.sort(key=lambda i: not twd.search(header[i]))
    cur = next((i for i, x in enumerate(n) if x.endswith("幣別")), None)
    out = []
    for r in rows:
        nm, u = re.sub(r"\s+", " ", r[name]).strip(), clean_num(r[unit])
        if not nm or re.match(r"(合計|小計|總計|總和)", nm) or not re.fullmatch(r"\d+(\.\d+)?", u) or not float(u):
            continue
        v = clean_num(r[vals[0]]) if vals else ""
        vc = "" if not vals else "台幣" if twd.search(header[vals[0]]) else r[cur].strip() if cur is not None else ""
        out.append((nm, u, v if re.fullmatch(r"\d+(\.\d+)?", v) else "", vc))
    return out


def clean_num(s):
    """'NT$ 1,234.5' -> '1234.5'；'(12.3%)' -> '-12.3'；看不懂就原樣保留。"""
    raw = (s or "").strip()
    t = raw.replace(",", "").replace("，", "").replace("％", "%").replace("−", "-").replace("－", "-")
    m = re.fullmatch(r"\D{0,6}?(\()?\s*([+-]?)\s*(?:[A-Z]{0,3}\$)?\s*(\d+(?:\.\d+)?)\s*(\))?\s*(?:%|元|[A-Z]{3})?\s*(\))?", t)
    if not m:
        return "" if raw in {"", "-", "--", "—", "N/A"} else raw
    neg = m.group(2) == "-" or (m.group(1) and (m.group(4) or m.group(5)))
    return ("-" if neg and float(m.group(3)) else "") + m.group(3)


def clean_date(s):
    """民國／西元都轉成 YYYY-MM-DD。"""
    m = re.fullmatch(r"\s*(?:民國)?\s*(\d{2,4})\s*[年/.\-]\s*(\d{1,2})\s*[月/.\-]\s*(\d{1,2})\s*日?\s*", s or "")
    if not m:
        return (s or "").strip()
    y = int(m.group(1))
    return "%04d-%02d-%02d" % (y + 1911 if y < 1000 else y, int(m.group(2)), int(m.group(3)))


def _clean(f, v):
    v = re.sub(r"\s+", " ", v or "").strip()
    return clean_num(v) if f in NUMERIC else clean_date(v) if f in DATES else v


def parse(table):
    """table = 二維文字。回傳 (種類, 資料)：list 保單清單 / kv 單張明細 / hold 標的明細 / None。"""
    rows = [r for r in table if any(c.strip() for c in r)]
    if not rows:
        return None, None
    for i, r in enumerate(rows[:4]):  # 找表頭
        fs = [field_of(c) for c in r]
        body = [x for x in rows[i + 1:] if len(x) == len(r)]
        if not body:
            continue
        if any(HOLD_KEY.search(_norm(c)) for c in r) and "保單號碼" not in fs and (
                len(r) >= 3 or any(_norm(c).endswith("單位數") for c in r)):
            return "hold", {"header": r, "rows": body}
        if "保單號碼" in fs and len([f for f in fs if f]) >= 2 and not any(
                field_of(c) for c in body[0]):
            out = []
            for b in body:
                d = {}
                for f, v in zip(fs, b):
                    if f and f not in d:
                        d[f] = _clean(f, v)
                if re.search(r"\d", d.get("保單號碼", "")):
                    out.append(d)
            if out:
                return "list", out
    d = {}
    for r in rows:  # 「欄名｜值｜欄名｜值」
        for k in range(0, len(r) - 1):
            f = field_of(r[k])
            if f and f not in d and not field_of(r[k + 1]) and r[k + 1].strip():
                d[f] = _clean(f, r[k + 1])
    if len(d) >= 2:
        return "kv", d
    return None, None


class Collector:
    """收集一家公司這次讀到的所有頁面。"""

    def __init__(self, company):
        self.company, self.policies, self.holds, self.raw, self.notes = company, {}, [], [], []

    def _merge(self, d, detail):
        no = d.get("保單號碼")
        if not no:
            return
        p = self.policies.setdefault(no, {})
        for f, v in d.items():
            if not v:
                continue
            if p.get(f) and p[f] != v and f in NUMERIC:
                self.notes.append("%s 的「%s」清單是 %s、明細是 %s，採用明細" % (no, f, p[f], v))
            if detail or not p.get(f):
                p[f] = v

    def add(self, page_name, tables, policy_no=None):
        """policy_no：從清單點進來的那張保單；明細頁沒寫保單號碼時靠它對應。"""
        kvs, holds = {}, []
        for t in tables:
            self.raw.append((page_name, policy_no or "", t))
            kind, d = parse(t)
            if kind == "list":
                for x in d:
                    self._merge(x, detail=False)
            elif kind == "kv":
                for f, v in d.items():
                    kvs.setdefault(f, v)
            elif kind == "hold":
                holds.append(d)
        shown = kvs.get("保單號碼")
        if policy_no and shown and _norm(shown) != _norm(policy_no):
            raise RuntimeError("點進 %s，畫面卻是 %s，為避免張冠李戴已停止" % (policy_no, shown))
        no = policy_no or shown
        if no:
            if kvs:
                self._merge(dict(kvs, **{"保單號碼": no}), detail=True)
            for h in holds:
                for r in h["rows"]:
                    self.holds.append((no, h["header"], r))


def save(col):
    """存一家公司的結果，回傳給報告用的文字行。"""
    if not col.policies:
        raise RuntimeError("沒有讀到任何保單（舊資料保留不動）")
    d = PERF / "每日" / today()
    write_csv(d / (col.company + "_原始.csv"), ["頁面", "保單號碼", "內容→"],
              [[pg, no] + r for pg, no, t in col.raw for r in t])
    if col.holds:
        write_csv(d / (col.company + "_標的明細.csv"), ["公司", "保單號碼", "內容→"],
                  [[col.company, no] + ["%s=%s" % p for p in zip(h, r)] for no, h, r in col.holds])
    hs = list(dict.fromkeys((no,) + x for no, h, r in col.holds for x in hold_rows(h, [r])))  # 同一表讀到兩次只算一次
    old_h = [r for r in read_csv(PERF / "標的明細_最新.csv") if r["公司"] != col.company]
    write_csv(PERF / "標的明細_最新.csv", HOLD_OUT, [[r[c] for c in HOLD_OUT] for r in old_h]
              + [[col.company] + list(x) + [now()] for x in hs])
    old = read_csv(PERF / "保單績效_最新.csv")
    mine = {r["保單號碼"]: r for r in old if r["公司"] == col.company}
    ts = now()
    new = [dict(p, 公司=col.company, 擷取時間=ts) for p in col.policies.values()]
    keep = [r for r in old if r["公司"] != col.company]
    allrows = sorted(keep + new, key=lambda r: (r["公司"], r["保單號碼"]))
    lines = ["%d 張" % len(new)] + col.notes
    for no in sorted(set(mine) - set(col.policies)):
        lines.append("⚠️ %s 上次有、這次沒看到（可能解約、停效或網站漏列）" % no)
    if mine:
        lines += ["🆕 新保單 %s %s" % (no, p.get("商品名稱", ""))
                  for no, p in col.policies.items() if no not in mine]
    for no, p in col.policies.items():
        try:
            a, b = float(mine[no]["保單價值"]), float(p["保單價值"])
        except (KeyError, ValueError, TypeError):
            continue
        if a and abs(b / a - 1) > 0.3:
            lines.append("⚠️ %s 保單價值 %s → %s，變動超過 30%%，請確認" % (no, mine[no]["保單價值"], p["保單價值"]))
    hist = read_csv(PERF / "保單績效_歷史.csv")
    hist = [r for r in hist if not (r["公司"] == col.company and r["擷取時間"][:10] == ts[:10])]
    write_csv(PERF / "保單績效_歷史.csv", OUT, [[r.get(c, "") for c in OUT] for r in hist + new])
    write_csv(PERF / "保單績效_最新.csv", OUT, [[r.get(c, "") for c in OUT] for r in allrows])
    write_xlsx(PERF / "保單績效_最新.xlsx", allrows)
    return lines


def write_xlsx(path, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "保單績效"
    ws.append(OUT)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in rows:
        line = []
        for f in OUT:
            v = r.get(f, "") or ""
            if f in NUMERIC and re.fullmatch(r"-?\d+(\.\d+)?", v):
                v = float(v)
            line.append(v)
        ws.append(line)
        for c in ws[ws.max_row]:
            if isinstance(c.value, str) and c.value[:1] in "=+-@":
                c.data_type = "s"  # 網頁文字不能變成公式
    ws.freeze_panes = "C2"
    for i, f in enumerate(OUT):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = 30 if f == "商品名稱" else 15
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def report(title, sections, name):
    text = "# %s　%s\n\n" % (title, now())
    for h, lines in sections:
        text += "## %s\n%s\n\n" % (h, "\n".join("- " + x for x in lines))
    write_text(DATA / name, text)
    return DATA / name
