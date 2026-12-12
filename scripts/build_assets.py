"""Builds the purple, animated SVGs used in the profile README.

Fonts (Space Grotesk, Inter, JetBrains Mono) are subset and embedded in each
SVG, so they look the same on every device. Run from the repo root:
    python scripts/build_assets.py <fonts_dir>
"""
import base64, html, io, os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

FONT_DIR = sys.argv[1] if len(sys.argv) > 1 else "fonts"
OUT = "assets"
os.makedirs(OUT, exist_ok=True)
E = html.escape

# ---------- palette (purple) ----------
BG = "#0d0a17"; BG2 = "#151025"; LINE = "#2a1f45"
P1 = "#a78bfa"; P2 = "#c084fc"; P3 = "#e879f9"; P4 = "#7c3aed"; P5 = "#6366f1"
TXT = "#ede9fe"; MUTED = "#a19ac0"; DIM = "#6f6890"; GREEN = "#86efac"

# ---------- fonts ----------
SRC = {
    "grotesk": ("SpaceGrotesk[wght].ttf", {"wght": 700}),
    "inter": ("Inter[opsz,wght].ttf", {"wght": 400, "opsz": 14}),
    "inter6": ("Inter[opsz,wght].ttf", {"wght": 600, "opsz": 14}),
    "mono": ("JetBrainsMono[wght].ttf", {"wght": 400}),
    "mono7": ("JetBrainsMono[wght].ttf", {"wght": 700}),
}
FAMILY = {"grotesk": "SG", "inter": "IN", "inter6": "IN6", "mono": "JB", "mono7": "JB7"}
_fonts = {}

def font(key):
    if key not in _fonts:
        fn, loc = SRC[key]
        f = TTFont(os.path.join(FONT_DIR, fn))
        axes = [a.tag if hasattr(a, "tag") else a.axisTag for a in f["fvar"].axes]
        instancer.instantiateVariableFont(f, {k: v for k, v in loc.items() if k in axes}, inplace=True)
        buf = io.BytesIO(); f.save(buf)
        _fonts[key] = buf.getvalue()
    return _fonts[key]

_metrics = {}
def width(text, key, size):
    if key not in _metrics:
        f = TTFont(io.BytesIO(font(key)))
        _metrics[key] = (f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm)
    cmap, hmtx, upm = _metrics[key]
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        total += hmtx[g][0] if g else upm * 0.6
    return total * size / upm

class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.parts, self.used = w, h, [], {}
    def text(self, x, y, s, key, size, fill, extra=""):
        self.used.setdefault(key, set()).update(s)
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[key]}" font-size="{size}" fill="{fill}" {extra}>{E(s)}</text>')
    def add(self, s):
        self.parts.append(s)
    def fontcss(self):
        out = []
        for key, chars in self.used.items():
            opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["kern", "liga", "calt"]
            sub = subset.Subsetter(opts)
            f = TTFont(io.BytesIO(font(key)))
            sub.populate(text="".join(sorted(chars)) + " "); sub.subset(f)
            buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:{FAMILY[key]};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        return "".join(out)
    def save(self, name, css="", defs=""):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
               f'<style>{self.fontcss()}{css}</style><defs>{defs}</defs>' + "\n".join(self.parts) + "</svg>")
        open(os.path.join(OUT, name), "w").write(svg)
        print(f"{name}: {len(svg)//1024} KB")

GRAD = (f'<linearGradient id="pg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{P1}"/>'
        f'<stop offset="0.5" stop-color="{P3}"/><stop offset="1" stop-color="{P5}"/></linearGradient>')
SHIMMER = (f'<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{P4}"/>'
           f'<stop offset="0.5" stop-color="{P3}"/><stop offset="1" stop-color="{P4}"/>'
           '<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="5s" repeatCount="indefinite"/></linearGradient>')

# ---------- header ----------
def header():
    W, H = 880, 230
    s = Svg(W, H)
    defs = GRAD + SHIMMER + (
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>'
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>'
        f'<linearGradient id="name" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{TXT}"/><stop offset="0.45" stop-color="{P2}"/><stop offset="1" stop-color="{P1}"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" values="0 0;0.3 0;0 0" dur="6s" repeatCount="indefinite"/></linearGradient>')
    s.add(f'<rect width="{W}" height="{H}" rx="20" fill="{BG}"/>')
    s.add('<g clip-path="url(#card)" filter="url(#blur)" opacity="0.75">'
          f'<circle cx="120" cy="40" r="120" fill="{P4}"><animate attributeName="cx" values="120;260;120" dur="12s" repeatCount="indefinite"/></circle>'
          f'<circle cx="760" cy="200" r="130" fill="{P3}" opacity="0.6"><animate attributeName="cy" values="200;120;200" dur="10s" repeatCount="indefinite"/></circle>'
          f'<circle cx="560" cy="0" r="90" fill="{P5}" opacity="0.7"><animate attributeName="cx" values="560;440;560" dur="14s" repeatCount="indefinite"/></circle></g>')
    # subtle grid
    grid = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}"/>' for x in range(40, W, 40)) + \
           "".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>' for y in range(40, H, 40))
    s.add(f'<g clip-path="url(#card)" stroke="{TXT}" stroke-opacity="0.035">{grid}</g>')
    s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="19" fill="none" stroke="url(#sh)" stroke-width="1.5" stroke-opacity="0.8"/>')
    s.text(56, 78, "Hi there, I'm", "inter6", 18, P1, 'class="up d1"')
    s.text(52, 138, "Aaditiya Reniya", "grotesk", 58, "url(#name)", 'class="up d2"')
    roles = ["Full Stack Developer @ Solmarkt", "Next.js · React · TypeScript · Node.js", "Building web + mobile products for India"]
    for i, r in enumerate(roles):
        s.add(f'<g class="role r{i}">')
        s.text(56, 182, "❯", "mono7", 18, P3)
        s.text(80, 182, r, "mono", 18, MUTED)
        s.add("</g>")
    css = (".up{opacity:0;animation:up .9s cubic-bezier(.2,.8,.2,1) forwards}.d1{animation-delay:.1s}.d2{animation-delay:.3s}"
           "@keyframes up{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
           ".role{opacity:0;animation:role 9s infinite}.r1{animation-delay:3s}.r2{animation-delay:6s}"
           "@keyframes role{0%{opacity:0;transform:translateY(8px)}4%,30%{opacity:1;transform:none}34%,100%{opacity:0;transform:translateY(-8px)}}")
    s.save("header.svg", css, defs)

# ---------- terminal ----------
def terminal():
    W, H = 880, 284
    s = Svg(W, H)
    s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BG}" stroke="{LINE}"/>')
    s.add(f'<rect x="1" y="1" width="{W-2}" height="40" rx="16" fill="{BG2}"/><rect x="1" y="26" width="{W-2}" height="15" fill="{BG2}"/>')
    s.add(f'<line x1="1" y1="41" x2="{W-1}" y2="41" stroke="{LINE}"/>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        s.add(f'<circle cx="{26+i*20}" cy="21" r="6" fill="{c}"/>')
    t = "aaditiya@solmarkt ~ zsh"
    s.text(W/2 - width(t, "mono", 13)/2, 26, t, "mono", 13, DIM)
    lines = [
        ("cmd", "whoami"),
        ("out", [("Aaditiya Reniya", TXT, "mono7"), ("  ·  Full Stack Developer  ·  India", MUTED, "mono")]),
        ("cmd", "cat about.txt"),
        ("out", [("I turn ideas into practical, working products,", MUTED, "mono")]),
        ("out", [("from the database to the UI, on web and mobile.", MUTED, "mono")]),
        ("cmd", "git log --author=aaditiya --since=1.year | stats"),
        ("out", [("460+ commits", GREEN, "mono7"), ("   ·   ", DIM, "mono"), ("370+ merged PRs", P2, "mono7")]),
    ]
    y, t0, size, lh = 74, 0.4, 15, 25
    for i, (kind, val) in enumerate(lines):
        if kind == "cmd":
            w = width(val, "mono", size) + 4
            dur = max(0.4, len(val) * 0.04)
            s.add(f'<clipPath id="c{i}"><rect x="52" y="{y-18}" height="26" width="0"><animate attributeName="width" from="0" to="{w:.1f}" begin="{t0:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>')
            s.add(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t0-0.25:.2f}s"/>')
            s.text(28, y, "❯", "mono7", size, P3)
            s.text(52, y, val, "mono", size, TXT, f'clip-path="url(#c{i})"')
            s.add("</g>")
            t0 += dur + 0.3
        else:
            s.add(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{t0:.2f}s" dur="0.35s" fill="freeze"/>')
            x = 52
            for txt, col, key in val:
                s.text(x, y, txt, key, size, col, 'xml:space="preserve"'); x += width(txt, key, size)
            s.add("</g>")
            t0 += 0.45
        y += lh
        if kind == "out" and i + 1 < len(lines) and lines[i+1][0] == "cmd":
            y += 8
    s.add(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t0:.2f}s"/>')
    s.text(28, y + 4, "❯", "mono7", size, P3)
    s.add(f'<rect x="52" y="{y-11}" width="9" height="18" rx="1" fill="{P1}"><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/></rect></g>')
    s.save("terminal.svg")

# ---------- tech stack ----------
STACK = [
    ("Languages", ["C", "C++", "JavaScript", "TypeScript", "HTML", "CSS"]),
    ("Frontend", ["React", "Next.js", "Redux", "React Query", "React Router", "React Hook Form", "Tailwind CSS", "Sass", "Bootstrap", "Semantic UI", "Framer Motion", "Vite"]),
    ("Backend", ["Node.js", "Express", "FastAPI", "Socket.io", "EJS", "REST APIs", "JWT Auth"]),
    ("Mobile", ["Expo", "React Native", "EAS"]),
    ("Database", ["MongoDB", "MySQL", "Firebase"]),
    ("Tools & Cloud", ["Git", "GitHub", "Vercel", "Render", "Razorpay", "Nodemon", "Canva"]),
]
def stack():
    W = 880; LX = 24; CX = 170; size = 13; ch = 28; gap = 8
    rows = []; y = 30
    for label, items in STACK:
        x = CX; row = []
        for it in items:
            w = width(it, "mono", size) + 26
            if x + w > W - 24:
                x = CX; y += ch + gap
            row.append((x, y, w, it)); x += w + gap
        rows.append((label, row[0][1], row)); y += ch + 18
    H = y + 6
    s = Svg(W, H)
    s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BG}" stroke="{LINE}"/>')
    n = 0
    for ri, (label, ly, row) in enumerate(rows):
        s.text(LX, ly + 19, label.upper(), "inter6", 11.5, P1, 'letter-spacing="1.2"')
        if ri:
            s.add(f'<line x1="24" y1="{ly-10}" x2="{W-24}" y2="{ly-10}" stroke="{LINE}" stroke-dasharray="2 4"/>')
        for x, yy, w, it in row:
            s.add(f'<g class="chip" style="animation-delay:{0.04*n:.2f}s">'
                  f'<rect x="{x:.1f}" y="{yy}" width="{w:.1f}" height="{ch}" rx="8" fill="{P4}" fill-opacity="0.14" stroke="{P1}" stroke-opacity="0.35"/>')
            s.text(x + 13, yy + 18.5, it, "mono", size, TXT)
            s.add("</g>"); n += 1
    css = ".chip{opacity:0;animation:pop .5s ease-out forwards}@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
    s.save("stack.svg", css)

# ---------- project cards ----------
CARDS = [
    ("solmarkt", "☀️", "Solmarkt", "CURRENT · PRIVATE",
     ["India's B2B solar marketplace connecting", "customers, EPC contractors, vendors and", "installers: RFQs, bidding and procurement."],
     ["Next.js", "TypeScript", "Tailwind", "MongoDB"]),
    ("enerjtic", "⚡", "Enerjtic", "BY SOLMARKT",
     ["Jobs, learning and community platform", "for India's solar industry, with recruiter", "tools, Razorpay payments and GST invoices."],
     ["Next.js", "React", "MongoDB", "Razorpay"]),
    ("enerjtic-app", "📱", "Enerjtic App", "BY SOLMARKT · ANDROID",
     ["Feed, jobs, resume builder and skill tests", "in 11 Indian languages, with push", "notifications, dark mode and OTA updates."],
     ["Expo", "React Native", "EAS"]),
    ("smart-switch", "🔌", "Smart Switch", "IOT",
     ["Control electrical appliances remotely", "for energy-efficient, user-friendly", "home automation."],
     ["IoT", "Web"]),
    ("freelancing", "💼", "Freelancing Website", "WEB",
     ["Freelancers create profiles, list services", "and connect with clients, with user", "authentication and project listings."],
     ["HTML", "CSS", "JavaScript"]),
]
def cards():
    W, H = 430, 224
    for slug, icon, title, tag, desc, tech in CARDS:
        s = Svg(W, H)
        defs = SHIMMER + (f'<radialGradient id="orb"><stop offset="0" stop-color="{P2}" stop-opacity="0.35"/><stop offset="1" stop-color="{P2}" stop-opacity="0"/></radialGradient>'
                          f'<clipPath id="cl"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16"/></clipPath>')
        s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BG}"/>')
        s.add(f'<g clip-path="url(#cl)"><circle cx="{W-40}" cy="20" r="110" fill="url(#orb)"><animate attributeName="r" values="95;120;95" dur="6s" repeatCount="indefinite"/></circle></g>')
        s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="none" stroke="url(#sh)" stroke-width="1.6"/>')
        s.add(f'<rect x="22" y="22" width="40" height="40" rx="11" fill="{P4}" fill-opacity="0.22" stroke="{P1}" stroke-opacity="0.4"/>'
              f'<text x="42" y="49" text-anchor="middle" font-size="20">{icon}</text>')
        s.text(76, 50, title, "grotesk", 22, TXT)
        tw = width(tag, "mono7", 10) + 1.2 * len(tag) + 18
        s.add(f'<rect x="{W-22-tw:.1f}" y="27" width="{tw:.1f}" height="22" rx="11" fill="{P4}" fill-opacity="0.18"/>')
        s.text(W - 22 - tw + 9, 42, tag, "mono7", 10, P2, 'letter-spacing="1.2"')
        for i, l in enumerate(desc):
            s.text(22, 96 + i * 22, l, "inter", 14.5, MUTED)
        x = 22
        for t in tech:
            w = width(t, "mono", 12) + 22
            s.add(f'<rect x="{x:.1f}" y="{H-48}" width="{w:.1f}" height="26" rx="8" fill="{P4}" fill-opacity="0.14" stroke="{P1}" stroke-opacity="0.35"/>')
            s.text(x + 11, H - 30.5, t, "mono", 12, TXT); x += w + 8
        s.save(f"{slug}.svg", "", defs)

# ---------- experience timeline ----------
EXPERIENCE = [
    {"role": "Full Stack Developer", "org": "Solmarkt", "where": "Solmarkt + Enerjtic", "when": "PRESENT", "now": True,
     "points": ["Working across both of the company's products, from database to UI",
                "Solmarkt: B2B solar marketplace with EPC, vendor, installer and customer dashboards",
                "Enerjtic: solar jobs and community platform, web + Android app, Razorpay and GST invoices",
                "Moved the data layer from Firebase to MongoDB  \u00b7  370+ merged pull requests"],
     "tech": ["Next.js", "TypeScript", "Tailwind CSS", "MongoDB", "Expo", "Razorpay"]},
    {"role": "Full Stack Developer Intern", "org": "Mirani Marketing", "when": "JUL – OCT 2026", "where": "Surat", "now": False,
     "points": ["Built and maintained features across the frontend and backend",
                "Worked on REST APIs, database integration and responsive UI with the team"],
     "tech": ["React", "Next.js", "Node.js", "MongoDB"]},
]
def experience():
    W = 880; CX = 34; X0 = 70; CW = W - X0 - 12
    y = 16; blocks = []
    for e in EXPERIENCE:
        h = 92 + len(e["points"]) * 24 + 46
        blocks.append((y, h, e)); y += h + 20
    H = y - 4
    s = Svg(W, H)
    defs = SHIMMER + (f'<linearGradient id="tl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P3}"/><stop offset="1" stop-color="{P4}" stop-opacity="0.2"/></linearGradient>')
    s.add(f'<line x1="{CX}" y1="26" x2="{CX}" y2="{H-20}" stroke="{LINE}" stroke-width="2"/>')
    s.add(f'<line x1="{CX}" y1="26" x2="{CX}" y2="26" stroke="url(#tl)" stroke-width="2.5"><animate attributeName="y2" from="26" to="{H-20}" dur="1.6s" fill="freeze"/></line>')
    for bi, (by, bh, e) in enumerate(blocks):
        d = 0.3 + bi * 0.45
        s.add(f'<g class="in" style="animation-delay:{d:.2f}s">')
        s.add(f'<rect x="{X0}" y="{by}" width="{CW}" height="{bh}" rx="16" fill="{BG}"/>')
        s.add(f'<rect x="{X0}" y="{by}" width="{CW}" height="{bh}" rx="16" fill="none" stroke="{"url(#sh)" if e["now"] else LINE}" stroke-width="1.5"/>')
        # node
        if e["now"]:
            s.add(f'<circle cx="{CX}" cy="{by+36}" r="9" fill="{P3}" opacity="0.35"><animate attributeName="r" values="9;17;9" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.45;0;0.45" dur="2s" repeatCount="indefinite"/></circle>')
        s.add(f'<circle cx="{CX}" cy="{by+36}" r="7" fill="{BG}" stroke="{P3 if e["now"] else P1}" stroke-width="2.5"/><circle cx="{CX}" cy="{by+36}" r="3" fill="{P3 if e["now"] else P1}"/>')
        s.text(X0 + 24, by + 42, e["role"], "grotesk", 22, TXT)
        s.text(X0 + 24, by + 68, "@ " + e["org"], "inter6", 15, P2)
        ow = width("@ " + e["org"], "inter6", 15)
        s.text(X0 + 24 + ow + 12, by + 68, "·  " + e["where"], "inter", 14, DIM)
        pill = e["when"]; pw = width(pill, "mono7", 11) + len(pill) * 1 + 26
        px = X0 + CW - 22 - pw
        s.add(f'<rect x="{px:.1f}" y="{by+22}" width="{pw:.1f}" height="26" rx="13" fill="{P4}" fill-opacity="{0.35 if e["now"] else 0.16}" stroke="{P3 if e["now"] else P1}" stroke-opacity="0.5"/>')
        if e["now"]:
            s.add(f'<circle cx="{px+14:.1f}" cy="{by+35}" r="3.5" fill="{GREEN}"><animate attributeName="opacity" values="1;0.2;1" dur="1.4s" repeatCount="indefinite"/></circle>')
            s.text(px + 23, by + 39, pill, "mono7", 11, TXT, 'letter-spacing="1"')
        else:
            s.text(px + 13, by + 39, pill, "mono7", 11, P2, 'letter-spacing="1"')
        for i, pt in enumerate(e["points"]):
            yy = by + 100 + i * 24
            s.add(f'<path d="M{X0+26} {yy-9} l6 4.5 l-6 4.5" fill="none" stroke="{P3}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
            s.text(X0 + 42, yy, pt, "inter", 14.5, MUTED)
        x = X0 + 24; cy = by + bh - 40
        for t in e["tech"]:
            w = width(t, "mono", 12) + 22
            s.add(f'<rect x="{x:.1f}" y="{cy}" width="{w:.1f}" height="26" rx="8" fill="{P4}" fill-opacity="0.14" stroke="{P1}" stroke-opacity="0.35"/>')
            s.text(x + 11, cy + 17.5, t, "mono", 12, TXT); x += w + 8
        s.add("</g>")
    css = ".in{opacity:0;animation:in .7s cubic-bezier(.2,.8,.2,1) forwards}@keyframes in{from{opacity:0;transform:translateX(18px)}to{opacity:1;transform:none}}"
    s.save("experience.svg", css, defs)

# ---------- education as code ----------
CODE = [
    [("// education.ts", "c")],
    [("export ", "k"), ("const ", "k"), ("education", "v"), (" = [", "p")],
    [("  {", "p")],
    [("    degree", "a"), (":  ", "p"), ('"B.Tech, Computer Science Engineering"', "s"), (",", "p")],
    [("    college", "a"), (": ", "p"), ('"Geetanjali Institute of Technical Studies, Udaipur"', "s"), (",", "p")],
    [("    year", "a"), (":    ", "p"), ('"2021 – 2025"', "s"), (",", "p")],
    [("  },", "p")],
    [("  { ", "p"), ("degree", "a"), (": ", "p"), ('"Class 12 (CBSE)"', "s"), (", ", "p"), ("school", "a"), (": ", "p"), ('"LBS Convent School, Kota"', "s"), (", ", "p"), ("year", "a"), (": ", "p"), ('"2021"', "s"), (" },", "p")],
    [("  { ", "p"), ("degree", "a"), (": ", "p"), ('"Class 10 (CBSE)"', "s"), (", ", "p"), ("school", "a"), (": ", "p"), ('"Gujarat Public School, Vadodara"', "s"), (", ", "p"), ("year", "a"), (": ", "p"), ('"2019"', "s"), (" },", "p")],
    [("];", "p")],
    [],
    [("export ", "k"), ("const ", "k"), ("certifications", "v"), (" = [", "p")],
    [('  "L&T Internship"', "s"), (",      ", "p"), ("// industry projects & team collaboration", "c")],
    [('  "Red Hat Training"', "s"), (",    ", "p"), ("// Linux system administration", "c")],
    [('  "Java Certificate"', "s"), (",    ", "p"), ("// Java programming fundamentals", "c")],
    [("];", "p")],
]
def education():
    W = 880; size = 13.5; lh = 23; top = 74
    H = top + len(CODE) * lh + 22
    s = Svg(W, H)
    col = {"k": P3, "v": "#93c5fd", "a": "#a5b4fc", "s": GREEN, "p": MUTED, "c": DIM}
    s.add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BG}" stroke="{LINE}"/>')
    s.add(f'<rect x="1" y="1" width="{W-2}" height="40" rx="16" fill="{BG2}"/><rect x="1" y="26" width="{W-2}" height="15" fill="{BG2}"/>')
    s.add(f'<line x1="1" y1="41" x2="{W-1}" y2="41" stroke="{LINE}"/>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        s.add(f'<circle cx="{26+i*20}" cy="21" r="6" fill="{c}"/>')
    # tabs
    tx = 96
    for name, active in [("education.ts", True), ("skills.ts", False), ("projects.ts", False)]:
        tw = width(name, "mono", 12.5) + 30
        if active:
            s.add(f'<rect x="{tx}" y="8" width="{tw:.1f}" height="34" rx="8" fill="{BG}"/><rect x="{tx}" y="39" width="{tw:.1f}" height="2" fill="{P3}"/>')
        s.text(tx + 15, 29, name, "mono", 12.5, TXT if active else DIM)
        tx += tw + 4
    s.add(f'<line x1="56" y1="52" x2="56" y2="{H-12}" stroke="{LINE}"/>')
    for i, toks in enumerate(CODE):
        y = top + i * lh
        s.add(f'<g class="ln" style="animation-delay:{0.15 + i*0.07:.2f}s">')
        num = str(i + 1)
        s.text(44 - width(num, "mono", 12.5), y, num, "mono", 12.5, DIM)
        x = 72
        for t, k in toks:
            s.text(x, y, t, "mono", size, col[k], 'xml:space="preserve"' + (' font-style="italic"' if k == "c" else ""))
            x += width(t, "mono", size)
        s.add("</g>")
    ycur = top + (len(CODE) - 1) * lh
    xc = 72 + width("];", "mono", size) + 2
    s.add(f'<rect x="{xc:.1f}" y="{ycur-13}" width="8" height="17" fill="{P1}" opacity="0"><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.01;0.5;0.5;1" dur="1s" begin="{0.15+len(CODE)*0.07:.2f}s" repeatCount="indefinite"/></rect>')
    css = ".ln{opacity:0;animation:ln .4s ease-out forwards}@keyframes ln{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}"
    s.save("education.svg", css)

# ---------- footer ----------
def footer():
    W, H = 880, 110
    s = Svg(W, H)
    defs = (f'<linearGradient id="wv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{P4}"/><stop offset="0.5" stop-color="{P3}"/><stop offset="1" stop-color="{P5}"/></linearGradient>')
    a = "M0 60 C 150 20, 290 100, 440 60 S 730 20, 880 60 V110 H0Z"
    b = "M0 60 C 150 100, 290 20, 440 60 S 730 100, 880 60 V110 H0Z"
    s.add(f'<path fill="url(#wv)" opacity="0.35"><animate attributeName="d" values="{a};{b};{a}" dur="8s" repeatCount="indefinite"/></path>')
    a2 = "M0 75 C 180 45, 300 105, 440 78 S 720 45, 880 75 V110 H0Z"
    b2 = "M0 75 C 180 105, 300 45, 440 78 S 720 105, 880 75 V110 H0Z"
    s.add(f'<path fill="url(#wv)" opacity="0.8"><animate attributeName="d" values="{a2};{b2};{a2}" dur="6s" repeatCount="indefinite"/></path>')
    msg = "Thanks for visiting  ·  let's build something together"
    s.text(W/2 - width(msg, "inter6", 14)/2, 30, msg, "inter6", 14, MUTED)
    s.save("footer.svg", "", defs)

header(); terminal(); experience(); stack(); cards(); education(); footer()
