"""官網公開文件：費率表、條款下載，有改版就留舊版並列出差異。不用登入。"""
import hashlib
import io
import os
import re
import time
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlparse

from common import DATA, now, read_csv, read_json, safe_name, today, write_csv, write_json

SOURCES = DATA / "設定" / "官網來源.json"
STATE = DATA / "設定" / "文件狀態.json"
DOCS = DATA / "費率條款"
KINDS = [("費率表", re.compile(r"費率|保費表|保險費表")), ("條款", re.compile(r"條款"))]
PRODUCT = re.compile(r"保險|壽險|附約|年金|健康險|醫療險|傷害險|附加條款|批註條款|商品")
FILE = re.compile(r"\.pdf($|\?)|download|getfile|openpdf|transportfile|\.ashx", re.I)
GENERIC = re.compile(r"^(保險|商品|保單)?(費率表?|條款|保費表|下載|檢視|查看|了解更多|更多|內容|詳情|pdf|點我|詳細|more|→|>|說明書|樣張|內容|\s|[()（）.])*$", re.I)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/143 Safari/537.36"}
WAIT = float(os.environ.get("AGENCY_WAIT", "1.5"))  # 每次抓取間隔，避免造成對方負擔


def kind_of(*texts):
    for t in texts:  # 先看連結文字，再看網址，最後看整列
        for k, rx in KINDS:
            if rx.search(t or ""):
                return k
    return None


def add_source(company, url):
    if not re.match(r"https?://", url):
        raise SystemExit("網址要以 http:// 或 https:// 開頭")
    s = read_json(SOURCES, {})
    c = s.setdefault(company, {"pages": [], "files": []})
    if re.search(r"\.pdf($|\?)", url, re.I):
        if url not in [f["url"] for f in c["files"]]:
            c["files"].append({"url": url, "name": "", "kind": kind_of(unquote(url)) or "費率表"})
    elif url not in c["pages"]:
        c["pages"].append(url)
    write_json(SOURCES, s)


def import_json(folder):
    """從現有的商品 JSON 撈出費率表／條款網址（例如 ~/wealth-app/medrate/out）。只讀，不會改到原檔。"""
    s, n = read_json(SOURCES, {}), 0
    root = Path(folder).expanduser()
    if not root.exists():
        raise SystemExit("找不到資料夾：%s" % root)

    def walk(o, names, key, comp):
        nonlocal n
        if isinstance(o, dict):
            nm = next((o[k] for k in ("name", "商品名稱", "title", "n") if isinstance(o.get(k), str)), names)
            for k, v in o.items():
                walk(v, nm, k, comp)
        elif isinstance(o, list):
            for v in o:
                walk(v, names, key, comp)
        elif isinstance(o, str):
            for u in re.findall(r"https?://[^\s\"'<>，。；、）)]+", o):
                k = kind_of(key, unquote(u), o.replace(u, ""))
                pdf = re.search(r"\.pdf($|\?)", u, re.I)
                c = s.setdefault(comp, {"pages": [], "files": []})
                if (pdf or k) and u not in [f["url"] for f in c["files"]]:
                    c["files"].append({"url": u, "name": names, "kind": k or "費率表"})
                    n += 1

    for p in sorted(root.rglob("*.json")):
        if p.name.startswith("_"):
            continue
        comp = p.stem if p.parent == root else p.relative_to(root).parts[0]
        try:
            walk(read_json(p, {}), p.stem, "", comp)
        except ValueError:
            continue
    write_json(SOURCES, {k: v for k, v in s.items() if v["pages"] or v["files"]})
    return n


def _t(x):
    return " ".join(x.get_text(" ").split())


def links(html, base):
    """回傳 [(網址, 連結文字, 商品名稱, 連結附近的說明)]"""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for x in soup(["script", "style", "noscript"]):
        x.decompose()
    h1 = next((_t(x) for x in soup.find_all("h1") if _t(x)), "")
    title = (h1 or (_t(soup.title) if soup.title else ""))[:60]
    out = []
    for a in soup.find_all("a", href=True):
        if a["href"].strip().lower().startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        text, near, name = _t(a) or a.get("title", ""), "", ""
        p = a
        for _ in range(8):  # 從連結往外找：先找旁邊的說明，再找同一張卡片裡的商品名
            p = p.parent
            if p is None or p.name in ("body", "html", "main"):
                break
            whole = _t(p)
            if len(whole) <= 60:
                near = whole
            for c in p.stripped_strings:
                c = " ".join(c.split())
                if 6 <= len(c) <= 60 and PRODUCT.search(c) and not GENERIC.match(c) and not re.search("[。，？！?!]", c):
                    name = c
                    break
            if name or len(whole) > 600:
                break
        out.append((urldefrag(urljoin(base, a["href"].strip()))[0], text, name or title, near))
    return out


class Fetcher:
    def __init__(self, ui):
        import requests
        self.ui, self.s, self.browser, self.pw = ui, requests.Session(), None, None
        self.s.headers.update(UA)

    def get(self, url, headers=None):
        time.sleep(WAIT)
        for k in range(3):
            try:
                r = self.s.get(url, headers=headers, timeout=60)
                if r.status_code < 500:
                    return r
            except OSError as e:
                if k == 2:
                    raise RuntimeError("連不上：%s" % type(e).__name__) from None
            time.sleep(2 * (k + 1))
        return r

    def rendered(self, url):
        """網頁內容是用程式畫出來的，才開看不見的 Chrome 讀。"""
        if not self.browser:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            exe = os.environ.get("AGENCY_CHROME")
            self.browser = self.pw.chromium.launch(**({"executable_path": exe} if exe else {"channel": "chrome"}))
        p = self.browser.new_page()
        p.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
        try:
            p.goto(url, timeout=60000)
            try:
                p.wait_for_load_state("networkidle", timeout=5000)
            except Exception:  # noqa: BLE001
                pass
            return p.content()
        finally:
            p.close()

    def close(self):
        if self.browser:
            self.browser.close()
            self.pw.stop()

    def page_links(self, url, quick=False, menu=()):
        """同一頁用兩種方式讀：直接下載＋用 Chrome 開（有些清單是載入後才出現的）。"""
        r = self.get(url)
        if r.status_code != 200:
            raise RuntimeError("打不開（HTTP %s）" % r.status_code)
        if "html" not in r.headers.get("Content-Type", "html"):
            return []
        if "charset" not in r.headers.get("Content-Type", "").lower():
            r.encoding = r.apparent_encoding
        plain = links(r.text, url)
        if quick and any(FILE.search(x[0]) and x[0] not in menu for x in plain):
            return plain
        got = {}
        for x in links(self.rendered(url), url) + plain:
            got.setdefault((x[0], x[1]), x)
        return list(got.values())

    def discover(self, page, max_pages=150):
        """從商品列表頁往下一層，找出費率表和條款。回傳 (檔案, 打不開的頁數)"""
        u0 = urlparse(page)
        root = "%s://%s/" % (u0.scheme, u0.netloc)
        try:  # 首頁也有的連結是選單，不是這一頁的商品
            menu = {x[0] for x in self.page_links(root)} - {page}
        except RuntimeError:
            menu = set()
        stem = re.sub(r"\.html?$", "", u0.path).rstrip("/")
        todo, seen, files, failed = [(page, 0)], set(), {}, 0
        while todo and len(seen) < max_pages:
            url, depth = todo.pop(0)
            if url in seen:
                continue
            seen.add(url)
            try:
                ls = self.page_links(url, quick=depth > 0, menu=menu)
            except Exception:  # noqa: BLE001
                if depth == 0:
                    raise
                failed += 1
                continue
            for u, text, name, near in ls:
                if u in menu or u == page:
                    continue
                if FILE.search(u):
                    k = kind_of(text, unquote(u), near) or ("條款" if re.search(r"/clause/", u, re.I) else None)
                    if k and not re.search(r"DM|說明書|導讀", text):
                        nm = text if PRODUCT.search(text) and not GENERIC.match(text) else name
                        files.setdefault(u, {"url": u, "kind": k, "name": nm})
                elif depth < 1 and urlparse(u).netloc == u0.netloc and "/en/" not in u and (
                        (len(stem) > 1 and urlparse(u).path.startswith(stem + "/"))
                        or re.search(r"product|detail", u, re.I)
                        or (PRODUCT.search(text) and not re.search("公告|說明|專區|通知", text))):
                    todo.append((u, depth + 1))
        if todo:
            self.ui.say("  ⚠️ 頁數很多，只看了前 %d 頁" % max_pages)
        return list(files.values()), failed


# ---------- 費率表解析 ----------
NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"


def pdf_text(data):
    import pdfplumber
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return [p.extract_text() or "" for p in pdf.pages]


def parse_rates(pages):
    """只解析看得懂的版型；看不懂就回報原因，絕不猜。
    版型一：「年齡 費率 年齡 費率」左男右女。版型二：「年齡 男 女」，可多個繳費年期並排。
    回傳 ([年期, 性別, 年齡, 費率, 單位, 頁], 問題)"""
    out, bad, term, unit = [], [], "", ""
    for pn, text in enumerate(pages, 1):
        sexes, terms, pair = [], [], False
        for line in text.splitlines():
            t = line.strip()
            m = re.search(r"單位\s*[:：]\s*(.+?)(?=\s*性別|$)", t)
            if m:
                unit = m.group(1).strip()
            m = re.search(r"(?:繳費)?年期\s*[:：]\s*(\d+)\s*年", t)
            if m:
                term, terms, sexes, pair = m.group(1), [], [], False
            ys = re.findall(r"(\d+)\s*年期", t)
            if ys and "半年" not in t:
                terms = ys
                if len(ys) == 1:
                    term = ys[0]
            sx = re.findall(r"男|女", t)
            if sx and len(sx) % 2 == 0 and not re.search(NUM, re.sub(r"\d+\s*年期?", "", t)):
                sexes = sx
            if len(re.findall(r"年齡", t)) >= 2:
                pair = True
            elif re.search(r"年齡", t):
                pair = False
            if not re.fullmatch(r"(?:(?:%s)\s*歲?\s*)+" % NUM, t):
                continue
            v = [x.replace(",", "") for x in re.findall(NUM, t)]
            if not v[0].isdigit() or int(v[0]) > 110 or len(v) < 3:
                continue
            if pair and sexes and len(v) == 2 * len(sexes) and len(set(v[::2])) == 1 and len(sexes) == 2 and term:
                out += [[term, s, int(v[0]), r, unit, pn] for s, r in zip(sexes, v[1::2])]
            elif not pair and sexes and len(v) == 1 + len(sexes) and (
                    len(terms) * 2 == len(sexes) or (len(sexes) == 2 and term)):
                ts = [x for x in terms for _ in (0, 1)] if len(terms) * 2 == len(sexes) else [term] * 2
                if len(terms) > 1 and sexes[:2] not in (["男", "女"], ["女", "男"]):
                    bad.append("第 %d 頁：年期和性別的排列看不懂" % pn)
                    continue
                out += [[y, s, int(v[0]), r, unit, pn] for y, s, r in zip(ts, sexes, v[1:])]
            else:
                bad.append("第 %d 頁：%s" % (pn, t[:40]))
    # 檢查：同一組不能重複、年齡要連續
    groups = {}
    for y, s, a, r, u, p in out:
        g = groups.setdefault((y, s), {})
        if a in g and g[a] != r:
            bad.append("%s 年期 %s性 %d 歲出現兩個不同費率（可能是不同計畫別）" % (y, s, a))
        g[a] = r
    for (y, s), g in groups.items():
        miss = set(range(min(g), max(g) + 1)) - set(g)
        if miss:
            bad.append("%s 年期 %s性 缺 %s 歲" % (y, s, "、".join(map(str, sorted(miss)[:5]))))
    if not out and not bad:
        bad.append("沒有找到看得懂的費率表格（可能是掃描圖片或特殊版型）")
    return out, bad


def diff_rates(old, new):
    key = lambda r: (str(r[0]), r[1], str(r[2]))  # noqa: E731
    a, b = {key(r): r[3] for r in old}, {key(r): r[3] for r in new}
    ch = [(k, a[k], b[k]) for k in a if k in b and float(a[k]) != float(b[k])]
    msg = []
    if ch:
        k, x, y = ch[0]
        msg.append("費率變動 %d 格，例：%s 年期 %s性 %s 歲 %s → %s" % (len(ch), k[0], k[1], k[2], x, y))
    if set(b) - set(a):
        msg.append("新增 %d 格" % len(set(b) - set(a)))
    if set(a) - set(b):
        msg.append("減少 %d 格" % len(set(a) - set(b)))
    return msg


def run(ui, only=None):
    src, state = read_json(SOURCES, {}), read_json(STATE, {})
    out, f = [], Fetcher(ui)
    try:
        for comp, c in src.items():
            if only and comp != only:
                continue
            ui.say("📄 %s" % comp)
            lines, files = [], {x["url"]: x for x in c["files"]}
            for p in c["pages"]:
                try:
                    got, failed = f.discover(p)
                    if failed:
                        lines.append("❌ %s 底下有 %d 個商品頁打不開" % (p, failed))
                    if not got:
                        lines.append("⚠️ 這一頁找不到費率表或條款：%s" % p)
                    for x in got:
                        files.setdefault(x["url"], x)
                except Exception as e:  # noqa: BLE001 - 一頁失敗不影響其他
                    lines.append("❌ %s：%s" % (p, str(e)[:120]))
            ok = 0
            for u, x in files.items():
                try:
                    lines += one(f, comp, x, state)
                    ok += 1
                except Exception as e:  # noqa: BLE001
                    lines.append("❌ %s（%s）：%s" % (x["name"] or u, x["kind"], str(e)[:120]))
                write_json(STATE, state)
            out.append((comp, ["檢查 %d 份，成功 %d 份" % (len(files), ok)] + (lines or ["沒有變動"])))
    finally:
        f.close()
    return out


def true_name(web, pages):
    """網頁上的名稱要能在 PDF 內文找到才採用，否則改用 PDF 第一頁的商品名。"""
    flat = lambda t: re.sub(r"[\s()（）－—\-]", "", t or "")  # noqa: E731
    head = "\n".join(pages[:2])
    if web and flat(re.sub(r"[(（].*", "", web)) in flat(head):
        return web
    for line in head.splitlines()[:25]:
        t = line.strip()
        if 6 <= len(t) <= 50 and re.search(r"(保險|壽險|附約|年金|附加條款|批註條款)([(（].*)?$", t) and not re.search(r"[。，：:]", t):
            return t
    return web


def one(f, comp, x, state):
    u, st = x["url"], state.get(x["url"], {})
    have = st.get("file") and (DOCS / st["file"]).exists()
    h = {}
    if have and st.get("etag"):
        h["If-None-Match"] = st["etag"]
    if have and st.get("lm"):
        h["If-Modified-Since"] = st["lm"]
    r = f.get(u, h)
    if r.status_code == 304:
        st["checked"] = now()
        return []
    if r.status_code in (404, 410):
        raise RuntimeError("官網已經沒有這份檔案（可能停售或換網址），舊檔保留")
    if r.status_code != 200:
        raise RuntimeError("HTTP %s" % r.status_code)
    data = r.content
    if not data[:1024].lstrip().startswith(b"%PDF"):
        raise RuntimeError("下載到的不是 PDF")
    try:
        pages = pdf_text(data)
    except Exception:  # noqa: BLE001
        pages = []
    text = "\n".join(pages).strip()
    digest = hashlib.sha256(text.encode() if text else data).hexdigest()  # 比內容，不比產檔時間
    new = {"etag": r.headers.get("ETag"), "lm": r.headers.get("Last-Modified"), "checked": now(),
           "hash": digest, "file": st.get("file"), "since": st.get("since") or today()}
    if have and st.get("hash") == digest:
        state[u] = new
        return []
    name = safe_name(true_name(x["name"], pages) or Path(unquote(urlparse(u).path)).stem)
    rel = st.get("file")
    if not rel:
        tag = hashlib.sha256(u.encode()).hexdigest()[:6]  # 同名商品不會互相蓋掉
        rel = "%s/%s/%s_%s.pdf" % (safe_name(comp), x["kind"], name, tag)
    dest = DOCS / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    msg = []
    if dest.exists():
        old = dest.parent / "舊版" / ("%s_到%s.pdf" % (dest.stem, today()))
        old.parent.mkdir(exist_ok=True)
        if not old.exists():
            os.replace(dest, old)
        msg.append("🔄 %s（%s）改版，舊版已留存" % (name, x["kind"]))
    else:
        msg.append("🆕 %s（%s）" % (name, x["kind"]))
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, dest)
    if x["kind"] == "費率表":
        rows, bad = parse_rates(pages)
        cp = dest.with_suffix(".csv")
        before = [[r["年期"], r["性別"], r["年齡"], r["費率"]] for r in read_csv(cp)]
        if rows and not bad:
            if before:
                msg += ["　" + m for m in diff_rates(before, rows) or ["費率數字沒有變"]]
            write_csv(cp, ["年期", "性別", "年齡", "費率", "單位", "頁"], rows)
            msg.append("　費率 %d 格已轉成表格" % len(rows))
        else:
            if cp.exists():  # 舊費率不能掛在新檔旁邊
                os.replace(cp, dest.parent / "舊版" / ("%s_到%s.csv" % (dest.stem, today())))
            msg.append("　👀 PDF 已下載，但沒有轉成表格，請人工看：%s" % "；".join(bad[:2]))
    state[u] = new
    new["file"], new["since"] = rel, today()
    return msg
