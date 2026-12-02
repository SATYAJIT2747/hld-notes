"""Tiny SVG diagram helpers. All colours come from CSS variables so diagrams follow the theme.

flow(w, h, nodes, edges)  - boxes + arrows
    nodes: {id: (cx, cy, label, kind[, width[, height]])}
        kind: box | client | db | cache | q | svc | ext | note | hot | ghost
    edges: [(a, b, label, opts)]  opts string may contain: dash, both, ok, bad, acc, curveU, curveD
seq(actors, steps, w)     - sequence diagram
    steps: (i, j, label[, opts]) arrow from actor i to actor j; ("note", i, text) or ("note", (i, j), text)
"""
import html, math, itertools

_uid = itertools.count(1)
CW = 7.5  # approx px per char at 13px


def _lines(label):
    return str(label).split("\n")


def _text(x, y, label, cls="t", size=14, anchor="middle"):
    ls = _lines(label)
    lh = size + 3
    y0 = y - (len(ls) - 1) * lh / 2 + size * 0.35
    spans = "".join(
        f'<tspan x="{x:.1f}" y="{y0 + k * lh:.1f}">{html.escape(s)}</tspan>' for k, s in enumerate(ls))
    return f'<text class="{cls}" text-anchor="{anchor}" font-size="{size}">{spans}</text>'


def _size(label, kind):
    ls = _lines(label)
    w = max(len(s) for s in ls) * CW + 28
    h = len(ls) * 17 + 20
    if kind == "db":
        h += 14
    if kind == "q":
        w += 34
    return max(w, 70), max(h, 38)


def _node(n):
    cx, cy, label, kind = n[:4]
    w, h = _size(label, kind)
    if len(n) > 4 and n[4]:
        w = n[4]
    if len(n) > 5 and n[5]:
        h = n[5]
    return cx, cy, w, h, label, kind


def _shape(cx, cy, w, h, label, kind):
    x, y = cx - w / 2, cy - h / 2
    if kind == "db":
        ry = 7
        body = (f'<path class="n db" d="M{x},{y+ry} v{h-2*ry} a{w/2},{ry} 0 0 0 {w},0 v{-(h-2*ry)}" />'
                f'<ellipse class="n db" cx="{cx}" cy="{y+ry}" rx="{w/2}" ry="{ry}" />')
        return body + _text(cx, cy + 4, label)
    if kind == "q":
        cells = "".join(f'<line class="qline" x1="{x + w - 10*k}" y1="{y+4}" x2="{x + w - 10*k}" y2="{y+h-4}"/>'
                        for k in range(1, 4))
        return f'<rect class="n q" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>{cells}' + _text(cx - 14, cy, label)
    if kind == "cache":
        return (f'<rect class="n cache" x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}"/>' + _text(cx, cy, label))
    if kind == "note":
        return _text(cx, cy, label, cls="t note", size=12)
    if kind == "ghost":
        return f'<rect class="n ghost" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>' + _text(cx, cy, label, cls="t dim")
    return f'<rect class="n {kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>' + _text(cx, cy, label)


def _clip(cx, cy, w, h, tx, ty, pad=3):
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = (w / 2 + pad) / abs(dx) if dx else 1e9
    sy = (h / 2 + pad) / abs(dy) if dy else 1e9
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def _marker(mid, cls):
    return (f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path class="ah {cls}" d="M0,0 L10,5 L0,10 z"/></marker>')


def _label(x, y, label, cls=""):
    ls = _lines(label)
    w = max(len(s) for s in ls) * 6.9 + 10
    h = len(ls) * 15 + 4
    return (f'<rect class="lbg" x="{x-w/2:.1f}" y="{y-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3"/>'
            + _text(x, y, label, cls=f"t el {cls}", size=12.5))


def flow(w, h, nodes, edges, cap=""):
    uid = next(_uid)
    N = {k: _node(v) for k, v in nodes.items()}
    defs = "".join(_marker(f"m{uid}{c}", c) for c in ("", "ok", "bad", "acc"))
    out_e, out_l = [], []
    for e in edges:
        a, b = e[0], e[1]
        lab = e[2] if len(e) > 2 else ""
        opts = e[3] if len(e) > 3 else ""
        col = "ok" if "ok" in opts else "bad" if "bad" in opts else "acc" if "acc" in opts else ""
        ax, ay, aw, ah_, *_ = N[a]
        bx, by, bw, bh, *_ = N[b]
        x1, y1 = _clip(ax, ay, aw, ah_, bx, by)
        x2, y2 = _clip(bx, by, bw, bh, ax, ay)
        # parallel offset for two-way separate arrows
        if "off" in opts:
            k = 6 if "off+" in opts else -6
            L = math.hypot(x2 - x1, y2 - y1) or 1
            nx, ny = -(y2 - y1) / L * k, (x2 - x1) / L * k
            x1, y1, x2, y2 = x1 + nx, y1 + ny, x2 + nx, y2 + ny
            lshift = (nx * 2.4, ny * 2.4)
        else:
            lshift = (0, 0)
        cls = f"e {col}" + (" dash" if "dash" in opts else "")
        ms = f'marker-start="url(#m{uid}{col})"' if "both" in opts else ""
        me = "" if "none" in opts else f'marker-end="url(#m{uid}{col})"'
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if "curveU" in opts or "curveD" in opts:
            bend = -40 if "curveU" in opts else 40
            L = math.hypot(x2 - x1, y2 - y1) or 1
            qx, qy = mx + (-(y2 - y1) / L) * bend, my + ((x2 - x1) / L) * bend
            out_e.append(f'<path class="{cls}" d="M{x1:.1f},{y1:.1f} Q{qx:.1f},{qy:.1f} {x2:.1f},{y2:.1f}" fill="none" {ms} {me}/>')
            mx, my = (x1 + 2 * qx + x2) / 4, (y1 + 2 * qy + y2) / 4
        else:
            out_e.append(f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {ms} {me}/>')
        if lab:
            out_l.append(_label(mx + lshift[0], my + lshift[1], lab, col))
    shapes = "".join(_shape(*N[k]) for k in N)
    svg = (f'<svg class="dg" viewBox="0 0 {w} {h}" width="{w}" role="img" aria-label="{html.escape(cap or "diagram")}">'
           f'<defs>{defs}</defs>{"".join(out_e)}{shapes}{"".join(out_l)}</svg>')
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure class="diagram">{svg}{c}</figure>'


def seq(actors, steps, w=None, cap=""):
    uid = next(_uid)
    n = len(actors)
    w = w or max(160 * n, 420)
    gap = (w - 40) / n
    xs = [20 + gap * (i + 0.5) for i in range(n)]
    y = 64
    body = []
    for s in steps:
        if s[0] == "note":
            who, text = s[1], s[2]
            ls = _lines(text)
            hh = len(ls) * 16 + 10
            if isinstance(who, tuple):
                xa, xb = xs[who[0]], xs[who[1]]
                x0, x1 = min(xa, xb) - 50, max(xa, xb) + 50
            else:
                ww = max(len(t) for t in ls) * 7 + 18
                x0, x1 = xs[who] - ww / 2, xs[who] + ww / 2
            body.append(f'<rect class="snote" x="{x0:.1f}" y="{y:.1f}" width="{x1-x0:.1f}" height="{hh}" rx="3"/>'
                        + _text((x0 + x1) / 2, y + hh / 2, text, cls="t", size=12.5))
            y += hh + 12
            continue
        i, j, lab = s[0], s[1], s[2]
        opts = s[3] if len(s) > 3 else ""
        col = "ok" if "ok" in opts else "bad" if "bad" in opts else "acc" if "acc" in opts else ""
        ls = _lines(lab)
        y += 14 * len(ls) + 2
        if i == j:
            x = xs[i]
            if i == n - 1:
                body.append(f'<path class="e {col}" d="M{x},{y} h-34 v16 h31" fill="none" marker-end="url(#m{uid}{col})"/>')
                body.append(_text(x - 42, y - 4 - 7 * (len(ls) - 1), lab, cls=f"t el {col}", size=12.5, anchor="end"))
            else:
                body.append(f'<path class="e {col}" d="M{x},{y} h34 v16 h-31" fill="none" marker-end="url(#m{uid}{col})"/>')
                body.append(_text(x + 42, y - 4 - 7 * (len(ls) - 1), lab, cls=f"t el {col}", size=12.5, anchor="start"))
            y += 30
            continue
        x1, x2 = xs[i], xs[j]
        d = 1 if x2 > x1 else -1
        dash = " dash" if "dash" in opts else ""
        body.append(f'<line class="e {col}{dash}" x1="{x1 + 4*d:.1f}" y1="{y}" x2="{x2 - 4*d:.1f}" y2="{y}" marker-end="url(#m{uid}{col})"/>')
        body.append(_label((x1 + x2) / 2, y - 10 - 7.5 * (len(ls) - 1), lab, col))
        y += 16
    H = y + 22
    defs = "".join(_marker(f"m{uid}{c}", c) for c in ("", "ok", "bad", "acc"))
    heads = "".join(
        f'<rect class="n {"client" if k == 0 else "svc"}" x="{xs[k]-gap/2+10:.1f}" y="8" width="{gap-20:.1f}" height="34" rx="5"/>'
        + _text(xs[k], 25, a, size=13.5) +
        f'<line class="life" x1="{xs[k]:.1f}" y1="42" x2="{xs[k]:.1f}" y2="{H-6}"/>'
        for k, a in enumerate(actors))
    svg = (f'<svg class="dg" viewBox="0 0 {w:.0f} {H:.0f}" width="{w:.0f}" role="img" aria-label="{html.escape(cap or "sequence diagram")}">'
           f'<defs>{defs}</defs>{heads}{"".join(body)}</svg>')
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure class="diagram">{svg}{c}</figure>'


# ---------- small HTML helpers used by content files ----------

def concepts(*pairs):
    return '<dl class="concepts">' + "".join(f'<div class="c"><dt>{t}</dt><dd>{d}</dd></div>' for t, d in pairs) + "</dl>"


def table(head, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table class="cmp {cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def h(t):
    return f'<h3 class="sub">{t}</h3>'


def p(t):
    return f"<p>{t}</p>"


def ul(*items):
    return "<ul class='pts'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(*items):
    return "<ol class='pts'>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def code(text, title="", lang=""):
    cap = f"<figcaption><span>{html.escape(title)}</span></figcaption>" if title else ""
    return f'<figure class="code">{cap}<pre><code class="language-{lang or "plaintext"}">{html.escape(text.strip())}</code></pre></figure>'


def analogy(t):
    return f'<p class="analogy"><span>Analogy</span>{t}</p>'


def tip(t, label="Interview tip"):
    return f'<p class="tipbox"><span>{label}</span>{t}</p>'


def L(id, n, yt, title, oneline, body, remember):
    return dict(id=id, n=n, yt=yt, title=title, oneline=oneline, body="".join(body), remember=remember)
