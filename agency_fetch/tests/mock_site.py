"""測試用的假經代區和假官網（資料全是編的）。"""
import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

POL = [("00%d23456" % i, "測試商品%d" % i, 100000 * i, 110000 * i) for i in range(1, 6)]
S = {"popup": False, "banner": True, "kick_after": None, "hits": 0, "wrong": False, "rate": 2404, "gone": False,
     "drop_menu": False, "tabs": False, "logins": [], "stamp": 0}


def page(b):
    return ("<!doctype html><meta charset=utf-8><body>" + b).encode()


def pdf(lines):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    pdfmetrics.registerFont(TTFont("zh", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", subfontIndex=0))
    f = io.BytesIO()
    c = canvas.Canvas(f)
    c.setFont("zh", 11)
    for i, t in enumerate(lines):
        c.drawString(50, 800 - i * 16, t)
    c.setSubject("產檔 %d" % S["stamp"])
    c.save()
    return f.getvalue()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def out(self, b, ct="text/html; charset=utf-8", code=200, **h):
        self.send_response(code)
        self.send_header("Content-Type", ct)
        for k, v in h.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        q = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        S["logins"].append(q)
        if q.get("pw") == ["秘密pw1"] and q.get("vcode") == ["7788"] and q.get("role") == ["agent"]:
            S["hits"] = 0
            return self.out(b"", code=302, Set_Cookie="sid=ok; Path=/", Location="/home")
        self.out(b"", code=302, Location="/login?role=agent&err=1")

    def do_GET(self):
        u = urlparse(self.path)
        q, p = parse_qs(u.query), u.path
        if p.startswith("/pub"):
            return self.pub(p)
        if p == "/login":
            if "role" not in q:
                return self.out(page("<a href='/login?role=agent'>經代人員</a> <a href='/login?role=vip'>保戶</a>"))
            return self.out(page("""<input placeholder=站內搜尋><form method=post action=/login><input type=hidden name=role value=%s>
              <table><tr><td>身分證字號</td><td><input name=uid></td></tr><tr><td>密碼</td><td><input type=password name=pw></td></tr>
              <tr><td>驗證碼</td><td><input name=vcode> 7788</td></tr></table><a href=#>忘記密碼</a><button>登 入</button></form>""" % q["role"][0]))
        S["hits"] += 1
        if "sid=ok" not in (self.headers.get("Cookie") or "") or (S["kick_after"] and S["hits"] > S["kick_after"]):
            return self.out(b"", code=302, Location="/login?role=agent")
        if p == "/home":
            b = "<div id=ann>公告 <button onclick=\"ann.remove()\">關閉</button></div>" if S["banner"] else ""
            b += "" if S["drop_menu"] else "<ul><li><a href=/svc target=main>保單服務</a></li></ul>"
            return self.out(page(b + "<iframe name=main width=1100 height=600></iframe>"))
        if p == "/svc":
            return self.out(page("<form action=/list><select name=st><option value=0>請選擇</option><option value=1>有效契約</option></select>"
                                 "<input type=submit value=查詢></form>"))
        if p == "/list":
            if q.get("st") != ["1"]:
                return self.out(page("查無資料"))
            n = int(q.get("p", ["1"])[0])
            tgt = " target=_blank" if S["popup"] else ""
            rows = "".join("<tr><td>%d</td><td><a href='/d?i=%d'%s>%s</a></td><td>王○明</td><td>%s</td><td>%s</td></tr>" % (
                k + 1, k, tgt, POL[k][0], POL[k][1], format(POL[k][3], ",")) for k in range((n - 1) * 3, min(n * 3, 5)))
            nav = "<a href='/list?st=1&p=%d'>下一頁</a>" % (n + 1) if n < 2 else "<span>下一頁</span>"
            return self.out(page("<table><tr><th>序</th><th>保單號碼</th><th>要保人</th><th>商品名稱</th><th>帳戶價值</th></tr>%s</table>%s" % (rows, nav)))
        if p == "/d":
            no, nm, paid, val = POL[int(q["i"][0])]
            if S["wrong"]:
                no = POL[0][0]
            hold = "<table><tr><th>標的名稱</th><th>單位數</th><th>報酬率</th></tr><tr><td>測試基金</td><td>12.5</td><td>88%</td></tr></table>"
            if S["tabs"] and "t" in q:
                return self.out(page(hold))
            return self.out(page("""<table><tr><th>保單號碼</th><td>%s</td><th>契約生效日</th><td>112/03/05</td></tr>
              <tr><th>累積所繳保費</th><td>NT$ %s</td><th>報酬率(含息)</th><td>(3.25%%)</td></tr></table>""" % (no, format(paid, ","))
              + ("<a href='/d?t=1&i=%s'>投資標的</a>" % q["i"][0] if S["tabs"] else hold)))
        self.out(b"", code=404)

    def pub(self, p):
        if p == "/pub":
            return self.out(page("<h1>商品</h1>" + "<a href=/x>其他</a>" * 16 + "<a href=/pub/product/1>商品甲</a><a href=/pub/product/2>商品乙</a>"))
        if p.startswith("/pub/product/"):
            i = p[-1]
            return self.out(page("<h1>測試商品%s</h1><li>說明<a href=/pub/f/r%s.pdf>費率表</a></li><a href=/pub/f/t%s.pdf>保單條款</a><a href=/pub/f/dm.pdf>DM</a>" % (i, i, i)))
        if p.endswith("r1.pdf"):
            return self.out(pdf(["繳費年期 : 6 年 單位: 每萬元", "年齡 男性 女性", "15 %s 2,300" % format(S["rate"], ","), "16 2,500 2,400"]), "application/pdf")
        if p.endswith("r2.pdf"):
            return self.out(pdf(["計畫別費率", "15 100 200 300"]), "application/pdf")
        if p.endswith(("t1.pdf", "t2.pdf")):
            if S["gone"] and "t2" in p:
                return self.out(b"", code=404)
            return self.out(pdf(["第一條 保險契約"]), "application/pdf")
        self.out(page("<h1>找不到</h1>"))


def start():
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, "http://127.0.0.1:%d" % s.server_port
