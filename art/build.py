"""Draws every SVG of the profile. Run: python art/build.py  (needs fonttools; text is outlined, no fonts shipped)"""
import json, math, pathlib, datetime
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = pathlib.Path(__file__).parent
FONT = instantiateVariableFont(TTFont("C:/Windows/Fonts/bahnschrift.ttf"), {"wght": 700, "wdth": 100})
GS, CMAP, UPM = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm

# ---------- fang alphabet: every letter ends in a tooth (100 x 152 grid) ----------
A = {
"P":"0,0 100,0 100,72 84,88 36,88 36,114 0,152|36,28 36,60 66,60 66,28",
"U":"0,0 36,0 36,98 64,98 64,0 100,0 100,116 50,152 0,116",
"N":"0,0 34,0 66,62 66,0 100,0 100,152 66,114 34,58 34,114 0,152",
"Y":"0,0 36,0 50,42 64,0 100,0 68,86 68,114 50,152 32,114 32,86",
"S":"20,0 100,0 100,46 64,30 36,30 36,54 82,54 100,70 100,118 0,152 0,100 36,112 64,102 64,84 18,84 0,68 0,20",
"H":"0,0 36,0 36,54 64,54 64,0 100,0 100,152 64,114 64,84 36,84 36,114 0,152",
"6":"20,0 100,0 100,30 36,30 36,54 100,54 100,118 50,152 0,118 0,20|36,82 36,104 50,113 64,104 64,82",
"R":"0,0 100,0 100,66 84,82 100,152 60,114 50,88 36,88 36,114 0,152|36,28 36,60 66,60 66,28",
"A":"20,0 80,0 100,20 100,152 64,114 64,90 36,90 36,114 0,152 0,20|36,30 36,62 64,62 64,30",
"B":"0,0 86,0 100,14 100,58 88,70 100,82 100,118 0,152|36,28 36,56 64,56 64,28|36,84 36,108 64,99 64,84",
"C":"0,0 100,0 100,36 64,36 64,30 36,30 36,100 64,100 64,92 100,92 100,118 50,152 0,118",
"E":"0,0 100,0 100,30 36,30 36,56 86,56 86,84 36,84 36,108 100,92 100,120 0,152",
"F":"0,0 100,0 100,30 36,30 36,58 86,58 86,86 36,86 36,114 0,152",
"I":"0,0 36,0 36,118 18,152 0,118",
"L":"0,0 36,0 36,106 100,90 100,120 0,152",
"M":"0,0 36,0 66,48 96,0 132,0 132,152 96,114 96,64 66,108 36,64 36,114 0,152",
"O":"0,0 100,0 100,116 50,152 0,116|36,30 36,98 64,98 64,30",
"Q":"0,0 100,0 100,158 60,130 0,130|36,30 36,100 64,100 64,30",
"T":"0,0 100,0 100,30 68,30 68,114 50,152 32,114 32,30 0,30",
}
def glyph(ch, x, y, s):
    d = ""
    for c in A[ch].split("|"):
        p = [tuple(map(float, q.split(","))) for q in c.split()]
        d += "M" + "L".join(f"{x+a*s:.1f} {y+b*s:.1f}" for a, b in p) + "Z"
    return d
def adv(ch): return max(float(q.split(",")[0]) for q in A[ch].split("|")[0].split())
def fang(t, x, y, h, gap=12):
    s, d = h/152, ""
    for ch in t:
        if ch == " ": x += 46*s; continue
        d += glyph(ch, x, y, s); x += (adv(ch)+gap)*s
    return d, x - gap*s
def txt(t, x, y, size, anchor="start"):
    s = size/UPM; names = [CMAP[ord(c)] for c in t]
    w = sum(GS[n].width for n in names)*s
    x -= {"start": 0, "middle": w/2, "end": w}[anchor]
    pen = SVGPathPen(GS, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        GS[n].draw(TransformPen(pen, (s, 0, 0, -s, x, y))); x += GS[n].width*s
    return pen.getCommands(), w
def P(d, fill, extra=""): return f'<path d="{d}" fill="{fill}" fill-rule="evenodd" {extra}/>'
def T(t, x, y, size, fill, anchor="start", extra=""): return f'<path d="{txt(t, x, y, size, anchor)[0]}" fill="{fill}" {extra}/>'

def jaw(x0, x1, yend, ymid, sign, n, gum, tooth):
    """Curved gum with n teeth. sign=1 teeth point down, -1 up."""
    c = 2*ymid - yend
    f = lambda t: (x0+(x1-x0)*t, (1-t)**2*yend + 2*t*(1-t)*c + t*t*yend)
    top = [f(i/40) for i in range(41)]
    inner, tips = [], []
    for i in range(n):
        a, b, m = f(i/n), f((i+1)/n), f((i+.5)/n)
        bell = math.sin(math.pi*(i+.5)/n)
        g = gum*(.6+.4*bell); L = tooth*(.55+.45*bell)*(1 if i % 2 == 0 else .74)
        lean = (.5-(i+.5)/n)*70
        inner += [(a[0]+3, a[1]+sign*g), (m[0]+lean, m[1]+sign*(g+L)), (b[0]-3, b[1]+sign*g)]
    pts = top + inner[::-1]
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"

def edge(w, h, n=17, depth=46):
    """Card silhouette whose bottom is a row of teeth."""
    base, s, pts = h-depth, w/n, [(0, 0), (w, 0)]
    for i in range(n, 0, -1):
        L = depth*(1 if i % 2 else .62)
        pts += [(i*s, base), ((i-.5)*s, base+L)]
    pts.append((0, base))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"

STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
def save(name, w, h, title, body, css=""):
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
         f'<title>{title}</title><style>{css}{STILL}</style>{body}</svg>')
    (HERE/name).write_text(s, encoding="utf-8"); print(name, len(s)//1024, "KB")

# ---------- hero ----------
def hero():
    W, H = 1280, 780
    name, end = fang("PUNYSH6R", 0, 0, 150, 24); x = (W-end)/2
    name, _ = fang("PUNYSH6R", x, 392, 150, 24)
    up = jaw(-30, 1310, 370, 196, 1, 17, 54, 112)
    lo = jaw(-30, 1310, 566, 742, -1, 17, 54, 112)
    eye = "M-78 -52C-70 -112 62 -116 82 -52C94 4 16 62 -44 92C-54 40 -84 8 -78 -52ZM28 -42A26 26 0 1 0 -24 -42A26 26 0 1 0 28 -42Z"
    clip = (f'<clipPath id="a"><rect x="-200" y="0" width="1700" height="478"/></clipPath>'
            f'<clipPath id="b"><rect x="-200" y="478" width="1700" height="400"/></clipPath>')
    body = f'<defs>{clip}</defs><rect width="{W}" height="{H}" fill="#000"/><g style="isolation:isolate">'
    for k, col, dx, dy in (("r", "#f00", -9, -2), ("g", "#0f0", 7, 0), ("b", "#00f", 1, 8)):
        body += (f'<g transform="translate({dx} {dy})" style="mix-blend-mode:screen"><g class="{k}">'
                 f'<g transform="translate({-dx*.45:.1f} {-dy*.4:.1f})" fill="{col}" fill-rule="evenodd"><g clip-path="url(#a)"><path d="{name}"/></g>'
                 f'<g clip-path="url(#b)"><path class="s" d="{name}" transform="translate(13 0)"/></g></g>'
                 f'<g fill="{col}" fill-rule="evenodd"><g transform="translate(300 122)"><path class="e" d="{eye}"/></g>'
                 f'<g transform="translate(980 122) scale(-1 1)"><path class="e" d="{eye}"/></g></g>'
                 f'<path class="u" d="{up}" fill="{col}" stroke="#000" stroke-width="9"/>'
                 f'<path class="l" d="{lo}" fill="{col}" stroke="#000" stroke-width="9"/></g></g>')
    body += "</g>"
    # 9s loop: bite, spring open, hold
    j = lambda n, s: (f"@keyframes {n}{{0%,2.5%{{transform:translateY({s*84}px)}}5.5%{{transform:translateY({s*-16}px)}}"
                      f"7.5%,96%{{transform:none}}98%{{transform:translateY({s*-12}px)}}100%{{transform:translateY({s*84}px)}}}}")
    sh = lambda n, x, y: (f"@keyframes {n}{{0%{{transform:translate({x}px,{y}px)}}1.5%{{transform:translate({-x*.7}px,{-y}px)}}"
                          f"3%{{transform:translate({x*.5}px,0)}}5%,52%{{transform:none}}52.6%{{transform:translate({x*.6}px,0)}}"
                          f"53.4%{{transform:translate({-x*.3}px,{y*.5}px)}}54%,99%{{transform:none}}100%{{transform:translate({x}px,{y}px)}}}}")
    css = (j("u", 1)+j("l", -1)+sh("r", -46, 6)+sh("g", 34, -4)+sh("b", 12, 26) +
           "@keyframes e{0%,3%{transform:scaleY(.25)}6%,66%{transform:none}67%{transform:scaleY(.08)}68.5%,97%{transform:none}100%{transform:scaleY(.25)}}"
           ".u{animation:u 9s linear infinite}.l{animation:l 9s linear infinite}.e{animation:e 9s linear infinite}"
           ".r{animation:r 9s steps(1) infinite}.g{animation:g 9s steps(1) infinite}.b{animation:b 9s steps(1) infinite}")
    save("hero.svg", W, H, "Punysh6r", body, css)

W, H = 1200, 520
def card(name, title, color, ink, big, body, css=""):
    d, _ = fang(big, 48, 44, 116)
    save(name, W, H, title, f'<path d="{edge(W, H)}" fill="{color}"/>' + P(d, ink) + body, css)

# ---------- btc: 365 real days ----------
def btc():
    data = json.loads((HERE/"regime.json").read_text()); n = len(data)
    x0, bw, base, top = 48, 820/n, 446, 214
    hi = max(d[1] for d in data); lo = min(d[1] for d in data)*.8
    y = lambda p: base-(base-top)*(p-lo)/(hi-lo)
    paths = {"#fff": "", "#000": "", "#8f8bff": ""}
    tone = lambda v: "#fff" if v >= 55 else "#000" if v < 45 else "#8f8bff"
    i = 0
    while i < n:
        c, k = tone(data[i][2]), i
        d = f"M{x0+i*bw:.1f} {base}"
        while k < n and tone(data[k][2]) == c:
            d += f"V{y(data[k][1]):.1f}H{x0+(k+1)*bw:.1f}"; k += 1
        paths[c] += d + f"V{base}Z"; i = k
    body = "".join(P(d, c) for c, d in paths.items())
    idx = [round(i*(n-1)/7) for i in range(8)]; css = ""
    for k, i in enumerate(idx):
        d, p, s = data[i]; dt = datetime.date.fromisoformat(d)
        lab = "Bullish" if s >= 55 else "Bearish" if s < 45 else "Sideways"
        px = x0+(i+.5)*bw
        body += (f'<g class="k k{k}" opacity="{1 if k == 7 else 0}">{P(f"M{px-14:.1f} {y(p)-30:.1f}h28l-14 24Z", "#fff")}'
                 + T(str(s), 906, 336, 176, "#fff") + T(lab, 912, 392, 46, "#fff")
                 + T(f"{dt.day} {dt:%b %Y}", 912, 440, 36, "#fff") + "</g>")
        a, b = k*12.5, (k+1)*12.5
        css += f"@keyframes k{k}{{0%{{opacity:{int(k==0)}}}{a}%{{opacity:1}}{b}%,100%{{opacity:0}}}}.k{k}{{animation:k{k} 12s steps(1) infinite}}"
    card("btc.svg", "BTC Quant: one year of daily bull and bear scores", "#1a00ff", "#fff", "BTC QUANT", body, css)

# ---------- splitmate: ten debts, two transfers ----------
def split():
    pts = {"+30": (500, 246), "\u201330": (1090, 246), "+20": (500, 408), "\u201320": (1090, 408), "0": (985, 327)}
    k = list(pts); body = '<g class="m" opacity="0" stroke="#000" stroke-width="7">'
    body += "".join(f'<path d="M{pts[a][0]} {pts[a][1]}L{pts[b][0]} {pts[b][1]}"/>' for i, a in enumerate(k) for b in k[i+1:]) + "</g>"
    def arrow(y): return f"M1040 {y-13}H604V{y-36}L556 {y}L604 {y+36}V{y+13}H1040Z"
    body += '<g class="t">' + P(arrow(246)+arrow(408), "#000") + "</g>"
    for t, (x, y) in pts.items():
        body += f'<circle cx="{x}" cy="{y}" r="46" fill="#000"/>' + T(t, x, y+13, 36, "#00ff3c", "middle")
    body += ('<g class="m" opacity="0">' + T("10", 44, 372, 190, "#000") + T("debts", 50, 436, 56, "#000") + "</g>"
             '<g class="t">' + T("2", 44, 372, 190, "#000") + T("transfers", 50, 436, 56, "#000") + "</g>")
    css = ("@keyframes m{0%,38%{opacity:1}42%,96%{opacity:0}100%{opacity:1}}@keyframes t{0%,40%{opacity:0}44%,95%{opacity:1}99%,100%{opacity:0}}"
           ".m{animation:m 8s linear infinite}.t{animation:t 8s linear infinite}")
    card("splitmate.svg", "SplitMate: ten debts become two transfers", "#00ff3c", "#000", "SPLITMATE", body, css)

# ---------- mailclean: the spam gets eaten ----------
def mail():
    rows = [("92", "SHEIN \u201380% only today", "Spam"), ("67", "Your account will be blocked", "Review"), ("0", "Electricity bill", "Inbox")]
    body = '<defs><clipPath id="m"><path d="M0 0H1090V520H0Z"/></clipPath></defs>'
    for i, (s, t, v) in enumerate(rows):
        y = 206+i*84; bg, fg = ("#fff", "#000") if i == 0 else ("#000", "#fff")
        r = (f'<path d="M48 {y}H866V{y+70}H48Z" fill="{bg}"/>' + T(s, 70, y+52, 50, fg)
             + T(t, 160, y+49, 38, fg) + T(v, 844, y+49, 38, fg, "end"))
        body += f'<g clip-path="url(#m)"><g class="x">{r}</g></g>' if i == 0 else r
    # head = two half discs hinged at (1110,241); teeth in white along the mouth
    def half(sg):
        t = "M900 241" + "".join(f"L{900+i*44+22} {241+sg*(40-i*8)}L{900+(i+1)*44} 241" for i in range(4)) + "Z"
        eye = ('<path d="M1030 118C1034 78 1100 78 1112 112C1118 146 1076 172 1046 190C1042 162 1026 146 1030 118Z" fill="#fff"/><circle cx="1072" cy="122" r="15" fill="#000"/>' if sg == 1 else "")
        return (f'<g transform="rotate({sg*16} 1110 241)"><g class="{"ju" if sg == 1 else "jl"}"><path d="M896 241A214 214 0 0 {1 if sg == 1 else 0} 1324 241Z" fill="#000"/>'
                f'<path d="{t}" fill="#fff"/>{eye}</g></g>')
    body += half(-1) + half(1)
    bite = lambda n, a: f"@keyframes {n}{{0%,44%,54%,64%,74%,100%{{transform:none}}49%,59%,69%{{transform:rotate({a}deg)}}}}"
    css = ("@keyframes x{0%,36%{transform:none}72%,88%{transform:translateX(1060px)}88.1%{transform:translateX(-900px)}96%,100%{transform:none}}"
           + bite("ju", -13) + bite("jl", 13) + ".x{animation:x 7s ease-in-out infinite}"
           ".ju,.jl{transform-origin:1110px 241px}.ju{animation:ju 7s infinite}.jl{animation:jl 7s infinite}")
    card("mailclean.svg", "MailClean: every email gets a score from 0 to 100", "#ff0022", "#fff", "MAILCLEAN", body, css)

# ---------- promptmaster: six parts ----------
def prompt():
    parts = [("R", "Role"), ("C", "Context"), ("T", "Task"), ("F", "Format"), ("R", "Rules"), ("E", "Examples")]
    body, css, step = '<path d="M0 200H1200V462H0Z" fill="#000"/>', "", 1104/6
    for i, (c, w) in enumerate(parts):
        x = 48+i*step; d = glyph(c, x, 234, 1)
        body += (f'<path d="{d}" fill="none" stroke="#ffee00" stroke-width="4"/>' + f'<g class="p{i}">' + P(d, "#ffee00") + "</g>" + T(w, x, 438, 38, "#fff"))
        a = 6+i*8
        css += f"@keyframes p{i}{{0%,{a}%{{opacity:0}}{a+1}%,96%{{opacity:1}}100%{{opacity:0}}}}.p{i}{{animation:p{i} 8s linear infinite}}"
    card("promptmaster.svg", "PromptMaster: role, context, task, format, rules, examples", "#ffee00", "#000", "PROMPTMASTER", body, css)

# ---------- stack strip ----------
def stack():
    words = ["Python", "TypeScript", "JavaScript", "Next.js", "React", "Tailwind CSS", "GSAP", "Streamlit", "scikit-learn", "Tesseract.js", "pytest", "Vitest", "GitHub Actions"]
    cols = ["#fff", "#ff0022", "#00ff3c", "#ffee00", "#fff", "#5b4dff"]; x, one = 0, ""
    for i, w in enumerate(words):
        d, wd = txt(w, x, 96, 84); one += f'<path d="{d}" fill="{cols[i % 6]}"/>'; x += wd+30
        one += P(f"M{x:.0f} 38h34l-17 58Z", "#fff"); x += 64
    body = f'<rect width="1200" height="136" fill="#000"/><g class="q"><g>{one}</g><g transform="translate({x:.0f} 0)">{one}</g></g>'
    save("stack.svg", 1200, 136, "Stack", body, f"@keyframes q{{to{{transform:translateX(-{x:.0f}px)}}}}.q{{animation:q 40s linear infinite}}")

for f in (hero, btc, split, mail, prompt, stack): f()
