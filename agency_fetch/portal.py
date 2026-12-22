"""經代區：開 Chrome、登入（帳密只在終端機輸入）、學一次路線、之後照路線自動讀。"""
import os
import re
import time

from common import DATA, now, read_json, safe_name, today, write_json
from tables import Collector, field_of

ROUTES = DATA / "設定" / "經代區.json"
PROFILE = DATA / "瀏覽器"
OPTIONAL = re.compile(r"^(關閉|我知道了|知道了|確定|同意|close|ok|x|×|✕|不再顯示|略過|稍後再說)$", re.I)
DANGER = re.compile(r"刪除|送出申請|確認送件|確認變更|確認贖回|確認轉換|確認申請|同意並送出|確認投保")
RELOGIN = re.compile(r"重複登入|已登入|(其他|另一).{0,8}登入")
MAX_PAGES, MAX_ROWS = 100, 2000
FIND_WAIT, IDLE_WAIT = 20, 6000  # 找按鈕最多等幾秒、等網頁靜下來最多幾毫秒

RECORDER = r"""
(() => {
 if (window.__agOn) return; window.__agOn = true;
 const t = s => (s || '').replace(/\s+/g, ' ').trim();
 const path = el => { const p = [];
   for (let e = el; e && e.nodeType === 1 && e !== document.documentElement; e = e.parentElement) {
     const same = e.parentElement ? [...e.parentElement.children].filter(x => x.tagName === e.tagName) : [e];
     p.unshift(e.tagName.toLowerCase() + (same.length > 1 ? `:nth-of-type(${same.indexOf(e) + 1})` : '')); }
   return p.join(' > '); };
 const desc = el => { const css = [], tag = el.tagName.toLowerCase();
   if (el.id && !/\d{4,}/.test(el.id)) css.push('#' + CSS.escape(el.id));
   const n = el.getAttribute('name');
   if (n) css.push(`${tag}[name="${CSS.escape(n)}"]` + (/^(radio|checkbox)$/.test(el.type) ? `[value="${CSS.escape(el.value)}"]` : ''));
   css.push(path(el));
   const isText = tag === 'input' && /^(button|submit)$/.test(el.type);
   return {css, tag, text: t(isText ? el.value : tag === 'input' || tag === 'select' ? '' : el.innerText).slice(0, 40)}; };
 document.addEventListener('click', e => {
   const raw = e.target; if (!raw || !raw.closest) return;
   const lab = raw.closest('label');
   if (lab && lab.control && lab.control !== raw && !lab.control.contains(raw)) return;
   const el = raw.closest('a,button,input,[onclick],[role=button],[role=menuitem],[role=tab],[role=link]') || raw;
   const tag = el.tagName.toLowerCase();
   if (/^(select|option|textarea|html|body)$/.test(tag)) return;
   if (tag === 'input' && !/^(button|submit|image|radio|checkbox)$/.test(el.type)) return;
   const s = Object.assign({kind: 'click'}, desc(el));
   const td = el.closest('td,th'), tr = el.closest('tr'), tb = el.closest('table');
   if (td && tr && tb && tr.rowIndex > 0)
     s.row = {header: [...tb.rows[0].cells].map(c => t(c.innerText)), col: td.cellIndex,
              nth: [...td.querySelectorAll('a,button,input,[onclick]')].indexOf(el)};
   window.__agSend(s);
 }, true);
 document.addEventListener('change', e => { const el = e.target;
   if (el.tagName === 'SELECT') window.__agSend(Object.assign({kind: 'select',
     label: t(el.selectedOptions[0] && el.selectedOptions[0].text)}, desc(el)));
 }, true);
})()
"""

VIS = "const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};"

LOGIN_FORM = "() => {" + VIS + r"""
 const pw = [...document.querySelectorAll('input[type=password]')].filter(vis)[0]; if (!pw) return null;
 const t = s => (s || '').replace(/\s+/g, ' ').trim();
 const scope = pw.form || document;
 document.querySelectorAll('[data-ag-f]').forEach(e => e.removeAttribute('data-ag-f'));
 document.querySelectorAll('[data-ag-go]').forEach(e => e.removeAttribute('data-ag-go'));
 const label = e => { let s = e.placeholder || e.getAttribute('aria-label') || (e.labels && e.labels[0] && t(e.labels[0].innerText)) || e.title;
   if (!s) { const td = e.closest('td'); s = td && td.previousElementSibling && t(td.previousElementSibling.innerText); }
   if (!s && e.previousSibling) s = t(e.previousSibling.textContent);
   return t(s || e.name || e.id || '欄位').slice(0, 30); };
 const f = [...scope.querySelectorAll('input')].filter(e => vis(e) && !e.disabled && !e.readOnly &&
   ['text', 'tel', 'email', 'number', 'password', ''].includes(e.getAttribute('type') || ''));
 const out = f.map((e, i) => { e.setAttribute('data-ag-f', i); const l = label(e);
   return {i, label: l, secret: e.type === 'password',
     captcha: e.type !== 'password' && /驗證|圖形|captcha|verif|checkcode|vcode/i.test(l + ' ' + e.name + ' ' + e.id)}; });
 const go = [...scope.querySelectorAll('button,input[type=submit],input[type=button],input[type=image],a')].filter(vis)
   .find(e => /^(會員|業務員)?(登入|登錄|確認登入|確定登入|送出|確定|login|signin|submit)$/i.test(((e.value && e.tagName === 'INPUT' ? e.value : e.innerText) || e.alt || e.title || '').replace(/\s+/g, '')));
 if (go) go.setAttribute('data-ag-go', '1');
 return {fields: out, go: !!go}; }"""

HAS_PW = "() => {" + VIS + "return [...document.querySelectorAll('input[type=password]')].some(vis)}"
HAS_OTP = "() => {" + VIS + r"""return [...document.querySelectorAll('input')].some(e => vis(e) && !e.readOnly &&
 /otp|簡訊|動態密碼|一次性|驗證碼/i.test([e.placeholder, e.name, e.id, e.title, e.labels && e.labels[0] && e.labels[0].innerText].join(' ')))}"""

TABLES = "() => {" + VIS + r"""
 const t = s => (s || '').replace(/\s+/g, ' ').trim();
 const cell = c => { const i = c.querySelector('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=button]):not([type=submit])');
   return t(c.innerText) || (i ? t(i.value) : ''); };
 const out = [...document.querySelectorAll('table')].filter(x => vis(x) && !x.querySelector('table')).map(x =>
   [...x.rows].filter(vis).map(r => [...r.cells].flatMap(c => [cell(c), ...Array(Math.min(c.colSpan, 30) - 1).fill('')])));
 for (const g of document.querySelectorAll('[role=table],[role=grid]')) if (g.tagName !== 'TABLE' && vis(g))
   out.push([...g.querySelectorAll('[role=row]')].map(r => [...r.querySelectorAll('[role=cell],[role=gridcell],[role=columnheader],[role=rowheader]')].map(c => t(c.innerText))));
 for (const d of document.querySelectorAll('dl')) if (vis(d)) {
   const dt = [...d.querySelectorAll('dt')], dd = [...d.querySelectorAll('dd')];
   if (dt.length && dt.length === dd.length) out.push(dt.map((x, i) => [t(x.innerText), t(dd[i].innerText)])); }
 return out.filter(x => x.length); }"""

# 找到清單第 i 列、當初點的那一格，做記號給程式點
ROW = r"""([h, col, nth, i]) => { const t = s => (s || '').replace(/\s+/g, ' ').trim();
 document.querySelectorAll('[data-ag-row]').forEach(e => e.removeAttribute('data-ag-row'));
 for (const tb of document.querySelectorAll('table')) {
   if (!tb.rows.length || tb.querySelector('table')) continue;
   if (JSON.stringify([...tb.rows[0].cells].map(c => t(c.innerText))) !== JSON.stringify(h)) continue;
   const hit = [...tb.rows].slice(1).map(r => { const c = r.cells[col]; if (!c) return null;
     const el = nth < 0 ? c : c.querySelectorAll('a,button,input,[onclick]')[nth];
     return el && t(r.innerText) ? [r, el] : null; }).filter(Boolean);
   if (i >= 0 && hit[i]) hit[i][1].setAttribute('data-ag-row', '1');
   return {n: hit.length, sig: hit.map(x => t(x[0].innerText)).join('|'),
           header: h, cells: i >= 0 && hit[i] ? [...hit[i][0].cells].map(c => t(c.innerText)) : []}; }
 return null; }"""

NEXT = "() => {" + VIS + r"""
 document.querySelectorAll('[data-ag-next]').forEach(e => e.removeAttribute('data-ag-next'));
 const el = [...document.querySelectorAll('a,button,input[type=button],input[type=submit]')].filter(vis).find(e =>
   /^(下一頁|下頁|次頁|下一页|next|next>|>|›)$/i.test(((e.tagName === 'INPUT' ? e.value : e.innerText) || e.title || e.getAttribute('aria-label') || '').replace(/\s+/g, '')));
 if (!el || el.disabled || /disabled/i.test(el.className) || el.getAttribute('aria-disabled') === 'true' ||
     (el.tagName === 'A' && !el.getAttribute('href') && !el.onclick)) return false;
 el.setAttribute('data-ag-next', '1'); return true; }"""


class NeedLogin(Exception):
    pass


class Portal:
    def __init__(self, ui, headless=False):
        self.ui, self.headless, self.events, self.recording, self.account = ui, headless, [], False, ""
        self.pw = self.ctx = self.page = None

    # ---------- 瀏覽器 ----------
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        PROFILE.mkdir(parents=True, exist_ok=True)
        self.pw = sync_playwright().start()
        opt = dict(headless=self.headless, viewport=None, locale="zh-TW", args=["--start-maximized"])
        exe = os.environ.get("AGENCY_CHROME")
        opt.update({"executable_path": exe} if exe else {"channel": "chrome"})
        try:
            self.ctx = self.pw.chromium.launch_persistent_context(str(PROFILE), **opt)
        except Exception:
            self.pw.stop()
            raise
        self.ctx.expose_binding("__agSend", lambda src, s: self._event(s))
        self.ctx.add_init_script(RECORDER)
        self.ctx.on("page", self._watch)
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        for p in self.ctx.pages:
            self._watch(p)
        return self

    def __exit__(self, *a):
        try:
            self.ctx.close()
        finally:
            self.pw.stop()

    def _watch(self, page):
        page.on("dialog", self._dialog)

    def _dialog(self, d):
        # 提示視窗：一般通知按確定；要選擇的只在「重複登入」時按確定，其他一律取消
        ok = d.type in ("alert", "beforeunload") or bool(RELOGIN.search(d.message))
        self.ui.say("  〔網站訊息〕%s → %s" % (d.message[:80], "確定" if ok else "取消"))
        d.accept() if ok else d.dismiss()

    def _event(self, s):
        if self.recording:
            self.events.append(s)

    def cur(self):
        """目前的分頁：最新開的那一個。"""
        self.page = self.ctx.pages[-1] if self.ctx.pages else self.ctx.new_page()
        return self.page

    def pump(self):
        try:
            self.cur().wait_for_timeout(150)
        except Exception:  # noqa: BLE001 - 使用者剛好關掉分頁
            time.sleep(0.1)

    def ask(self, prompt, secret=False):
        return self.ui.ask(prompt, secret, self.pump)

    def settle(self):
        p = self.cur()
        p.wait_for_timeout(500)
        p = self.cur()
        for state, ms in (("domcontentloaded", 30000), ("networkidle", IDLE_WAIT)):
            try:
                p.wait_for_load_state(state, timeout=ms)
            except Exception:  # noqa: BLE001 - 有些網站永遠有背景連線
                pass
        return p

    def frames(self, js, arg=None):
        """在每個框架執行，回傳 [(frame, 結果)]。"""
        out = []
        for f in self.cur().frames:
            try:
                out.append((f, f.evaluate(js, arg)))
            except Exception:  # noqa: BLE001 - 框架換頁中
                pass
        return out

    def any(self, js):
        return any(r for _, r in self.frames(js))

    def goto(self, url):
        for p in self.ctx.pages[1:]:
            p.close()
        self.cur().goto(url, wait_until="domcontentloaded", timeout=60000)
        self.settle()

    # ---------- 登入 ----------
    def login(self, name, r):
        """只在使用者坐在終端機前才會呼叫。帳密只在記憶體，用完就丟。"""
        self.goto(r["login"])
        for s in r.get("pre", []):
            self.step(s)
        for _ in range(16):  # 有些登入頁載入比較慢
            if self.any(HAS_PW):
                break
            self.cur().wait_for_timeout(500)
        else:
            if self.ask("  沒看到密碼欄。請在 Chrome 視窗登入 %s，好了按 Enter（輸入 s 跳過）：" % name).lower() == "s":
                raise NeedLogin("你選擇跳過")
        for _ in range(2):  # 最多兩次，避免帳號被鎖
            form = next(((f, x) for f, x in self.frames(LOGIN_FORM) if x), None)
            if not form:
                break
            frame, info = form
            self.ui.say("\n🔐 %s 登入（密碼不會顯示、也不會存檔；直接按 Enter 可跳過這家）" % name)
            for fd in info["fields"]:
                if fd["captcha"]:
                    v = self.ask("  看 Chrome 視窗的圖，輸入%s：" % fd["label"])
                elif fd["secret"]:
                    v = self.ask("  %s（輸入時不會顯示）：" % fd["label"], secret=True)
                else:
                    v = self.ask("  %s：" % fd["label"])
                if not v:
                    raise NeedLogin("你選擇跳過")
                box = frame.locator('[data-ag-f="%d"]' % fd["i"])
                box.fill("")
                box.press_sequentially(v, delay=25)
                v = None
            if info["go"]:
                frame.locator("[data-ag-go]").click()
            else:
                frame.locator("input[type=password]:visible").first.press("Enter")
            for _ in range(10):
                self.settle()
                if not self.any(HAS_PW):
                    break
                self.cur().wait_for_timeout(500)
            if not self.any(HAS_PW):
                break
            self.ui.say("  還停在登入畫面，可能是密碼或驗證碼打錯，請看 Chrome 視窗的訊息。")
        if self.any(HAS_PW) or self.any(HAS_OTP):
            a = self.ask("  請在 Chrome 視窗手動完成登入，好了按 Enter（輸入 s 跳過）：")
            if a.lower() == "s" or self.any(HAS_PW):
                raise NeedLogin("沒有登入成功")
        self.ui.say("  ✅ 已登入 %s" % name)

    # ---------- 走路線 ----------
    def locate(self, s, timeout):
        end = time.time() + timeout
        while True:
            for f in self.cur().frames:
                sels = list(s["css"])
                for css in sels + ([None] if s.get("text") else []):
                    try:
                        loc = f.locator(css) if css else f.locator(s["tag"]).filter(
                            has_text=re.compile(r"^\s*%s\s*$" % re.escape(s["text"]).replace(r"\ ", r"\s+")))
                        for i in range(min(loc.count(), 5)):
                            x = loc.nth(i)
                            if not x.is_visible():
                                continue
                            got = x.evaluate("e=>((e.tagName==='INPUT'?(/^(button|submit)$/.test(e.type)?e.value:''):e.tagName==='SELECT'?'':e.innerText)||'').replace(/\\s+/g,' ').trim().slice(0,40)")
                            if got == s.get("text", ""):  # 文字對不上就不點，避免點錯
                                return x
                    except Exception:  # noqa: BLE001 - 換頁中，下一輪再找
                        pass
            if time.time() > end:
                return None
            self.cur().wait_for_timeout(300)

    def step(self, s):
        opt = bool(OPTIONAL.match(s.get("text") or ""))
        x = self.locate(s, 2 if opt else FIND_WAIT)
        if not x:
            if opt:
                return  # 今天沒有跳公告，不用關
            raise RuntimeError("找不到「%s」，網站可能改版，請重新教一次路線" % (s.get("text") or s["css"][0]))
        if s["kind"] == "select":
            x.select_option(label=s["label"])
        else:
            x.click()
        self.settle()

    def walk(self, steps):
        for s in steps:
            self.step(s)

    def tables(self):
        return [t for _, ts in self.frames(TABLES) for t in (ts or [])]

    def row(self, r, i=-1):
        for f, x in self.frames(ROW, [r["header"], r["col"], r["nth"], i]):
            if x:
                return f, x
        return None, None

    def wait_row(self, r, want_sig=None, timeout=15):
        end = time.time() + timeout
        while time.time() < end:
            _, x = self.row(r)
            if x and x["n"] and (want_sig is None or x["sig"] == want_sig):
                return x
            self.cur().wait_for_timeout(300)
        return None

    def sig(self):
        return repr(self.tables())

    def next_page(self):
        before = self.sig()
        for f, ok in self.frames(NEXT):
            if ok:
                f.locator("[data-ag-next]").click()
                for _ in range(20):
                    self.settle()
                    if self.sig() != before:
                        return True
                return False
        return False

    def collect(self, name, r):
        col = Collector(name)
        for n, page in enumerate(r["pages"]):
            if n:
                self.goto(r["home"])
                if self.any(HAS_PW):
                    raise NeedLogin("讀到一半被登出")
            self.walk(page["steps"])
            self._page(col, page, r["home"])
        return col

    def _page(self, col, page, home):
        title, row, seen = page["name"], page.get("row"), set()
        for pg in range(MAX_PAGES):
            if row and not self.wait_row(row):
                raise RuntimeError("「%s」找不到保單清單，網站可能改版，請重新教一次路線" % title)
            s = self.sig()
            if s in seen:
                return
            seen.add(s)
            col.add(title, self.tables())
            if row:
                self._details(col, page, home, pg)
            if not self.next_page():
                return
        raise RuntimeError("「%s」超過 %d 頁，已停止" % (title, MAX_PAGES))

    def _details(self, col, page, home, pg):
        row = page["row"]
        base = self.wait_row(row)
        if base["n"] > MAX_ROWS:
            raise RuntimeError("清單超過 %d 列，已停止" % MAX_ROWS)
        nos = [k for k, h in enumerate(row["header"]) if field_of(h) == "保單號碼"]
        for i in range(base["n"]):
            f, x = self.row(row, i)
            no = x["cells"][nos[0]] if nos else None
            tabs, before = len(self.ctx.pages), self.sig()
            f.locator("[data-ag-row]").click()
            for _ in range(20):
                self.settle()
                if len(self.ctx.pages) > tabs or self.sig() != before:
                    break
            else:
                raise RuntimeError("點了第 %d 張保單沒有反應" % (i + 1))
            col.add(page["name"] + "-明細", self.tables(), no)
            for s in page.get("after", []):  # 績效、投資標的常在不同分頁，每一頁都讀
                self.step(s)
                col.add(page["name"] + "-明細", self.tables(), no)
            self.ui.say("    %d/%d 張（第 %d 頁）" % (i + 1, base["n"], pg + 1))
            # 回到清單：彈出視窗就關掉；同一頁就按上一頁；不行就從頭走一次
            if len(self.ctx.pages) > tabs:
                for p in self.ctx.pages[tabs:]:
                    p.close()
            else:
                try:
                    self.cur().evaluate("() => { setTimeout(() => history.back(), 0) }")  # 框架頁也適用
                    self.settle()
                except Exception:  # noqa: BLE001
                    pass
            if not self.wait_row(row, base["sig"], 4):
                self.goto(home)
                if self.any(HAS_PW):
                    raise NeedLogin("讀到一半被登出")
                self.walk(page["steps"])
                for _ in range(pg):
                    self.wait_row(row)
                    self.next_page()
                if not self.wait_row(row, base["sig"]):
                    raise RuntimeError("看完第 %d 張後回不到清單" % (i + 1))

    # ---------- 教路線 ----------
    def _record(self, prompt):
        self.pump()
        self.events, self.recording = [], True
        a = self.ask(prompt)
        self.pump()
        self.recording = False
        bad = [e["text"] for e in self.events if DANGER.search(e.get("text") or "")]
        if bad:
            raise RuntimeError("路線裡有「%s」，這會送出申請或變更，程式不會記錄。請重教一次" % bad[0])
        return a, self.events

    def teach(self, name, url):
        ui = self.ui
        r = {"login": url, "taught": now(), "pages": []}
        self.goto(url)
        ui.say("\n如果登入前要先選身分（例如「經代」「業務員」），現在在 Chrome 視窗點好；帳號密碼先不要打。")
        _, r["pre"] = self._record("好了按 Enter：")
        if self.any(HAS_PW):
            self.login(name, dict(r, login=self.cur().url, pre=[]) if not r["pre"] else r)
        else:
            self.ask("沒看到密碼欄。請在 Chrome 視窗手動登入，好了按 Enter：")
        r["home"] = self.cur().url
        while True:
            ui.say("\n👉 在 Chrome 視窗，從登入後的首頁一路點到「保單清單」或「保單績效」那一頁，看到表格就停。"
                   "\n   （自己打字的欄位不會記錄；要用下拉選單或按鈕選條件）")
            _, steps = self._record("到了按 Enter：")
            found = self.tables()
            ui.say("   這一頁有 %d 個表格，記下 %d 個動作：%s" % (
                len(found), len(steps), " → ".join(s.get("text") or s.get("label") or "(圖示)" for s in steps)))
            page = {"name": self.ask("幫這一頁取個名字（例如 保單清單）：") or "第%d頁" % (len(r["pages"]) + 1), "steps": steps}
            if self.ask("績效要點進每一張保單才看得到嗎？(y/n)：").lower() == "y":
                ui.say("👉 請點進「任一張」保單。如果績效和投資標的（單位數）在不同分頁，每個分頁都點一次。")
                _, ev = self._record("到了按 Enter：")
                k = next((i for i, e in enumerate(ev) if e.get("row")), None)
                if k is None:
                    ui.say("⚠️ 你點的東西不在表格的列裡，程式沒辦法自動一張一張點。這一頁先只讀清單。")
                else:
                    page["row"], page["after"] = ev[k]["row"], ev[k + 1:]
            r["pages"].append(page)
            if self.ask("還有其他頁面要讀嗎？(y/n)：").lower() != "y":
                break
            self.goto(r["home"])
        routes = read_json(ROUTES, {})
        routes[name] = r
        write_json(ROUTES, routes)
        ui.say("✅ 已記住 %s 的路線。" % name)

    def debug_shot(self, name):
        p = DATA / "除錯" / ("%s_%s.png" % (today(), safe_name(name)))
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.cur().screenshot(path=str(p), full_page=True)
            return "截圖：%s" % p
        except Exception:  # noqa: BLE001
            return "（截圖失敗）"
