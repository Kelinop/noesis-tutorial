#!/usr/bin/env python3
"""Delivery checks for noesis-tutorial pages.

    python3 references/verify.py PAGE.html                  static + rendered
    python3 references/verify.py PAGE.html --static-only    no browser needed
    python3 references/verify.py PAGE.html --shots DIR      also write PNGs
    python3 references/verify.py PAGE.html --shots DIR --at sec-03 ...
                                                            viewport shots at ids

Static checks use the standard library only. Rendered checks drive a headless
Chrome through its command line, so no Node, driver, or package manager is
involved. Exit status is 1 when any error is reported.

Errors are Invariant violations from visual-language.md; warnings are signals
that need a human decision.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

META_DISCOURSE = [
    ("gate jargon", r"\bG[1-9]\d?\s*(?:切角|层级|色阶|门|嵌套|容器|组件|图版|面板|规范)"),
    ("plan jargon", r"(?:档案节|timetable|不进图版|图版不进|元话语)"),
    ("component jargon", r"(?:嵌套面板|切角容器|双段式|实心锚点|洗色层|中间调载体|图版系统|组件词汇|构成主义)"),
    ("placeholder", r"(?:TODO|TBD|FIXME|占位|待补|lorem ipsum)"),
    ("reader address", r"(?:读者|各位读者)(?:将|会|可以|需要|应该)"),
    ("self narration", r"(?:本节|本文|下一节|上一节|这一节)(?:将|会|旨在|介绍)"),
    ("authorial we", r"我们(?:将|会|先|接下来)"),
    ("page self-reference", r"(?:在这(?:篇|个)|作为一个)(?:教程|页面|文章|文档)"),
]


class PageScan(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: dict[str, int] = {}
        self.anchors: list[str] = []
        self.aria_refs: list[tuple[str, str]] = []
        self.imgs_no_alt: list[str] = []
        self.inline_styles: list[tuple[str, str]] = []
        self.styles: list[str] = []
        self.text: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self.svg_no_viewbox = 0
        self.svg_text_small: list[tuple[str, float]] = []
        self.local_css: list[str] = []
        self.local_js: list[str] = []
        self.remote_js: list[str] = []
        self.figures = 0
        self.figcaptions = 0
        self.lang: str | None = None
        self.title = ""
        self._skip = 0
        self._svg = 0
        self._heading: tuple[int, list[str]] | None = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a and a["id"]:
            self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1
        if tag == "a" and (a.get("href") or "").startswith("#"):
            self.anchors.append(a["href"][1:])
        for attr in ("aria-labelledby", "aria-describedby"):
            if a.get(attr):
                self.aria_refs.extend((attr, tok) for tok in a[attr].split())
        if tag == "img" and "alt" not in a:
            self.imgs_no_alt.append(a.get("src", "(no src)")[:60])
        if "style" in a:
            self.inline_styles.append((tag, a["style"][:70]))
        if tag == "style":
            self._skip += 1
        if tag == "script":
            self._skip += 1
            src = a.get("src")
            if src:
                (self.remote_js if src.startswith(("http:", "https:", "//")) else self.local_js).append(src)
        if tag == "link" and "stylesheet" in (a.get("rel") or ""):
            href = a.get("href", "")
            # A remote stylesheet is the documented Google Fonts exception; a local one breaks the single-file contract.
            if not href.startswith(("http:", "https:", "//", "data:")):
                self.local_css.append(href)
        if tag == "svg":
            self._svg += 1
            if "viewBox" not in a and "viewbox" not in a:
                self.svg_no_viewbox += 1
        if tag == "text" and self._svg:
            size = a.get("font-size")
            if size is None and a.get("style"):
                m = re.search(r"font-size:\s*([\d.]+)px", a["style"])
                size = m.group(1) if m else None
            if size and size.endswith("px"):
                try:
                    if float(size[:-2]) < 11:
                        self.svg_text_small.append((a.get("id", ""), float(size[:-2])))
                except ValueError:
                    pass
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = (int(tag[1]), [])
        if tag == "figure":
            self.figures += 1
        if tag == "figcaption":
            self.figcaptions += 1
        if tag == "title":
            self._in_title = True

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "style" or tag == "script":
            self._skip = max(0, self._skip - 1)
        if tag == "svg":
            self._svg = max(0, self._svg - 1)
        if tag == "title":
            self._in_title = False
        if self._heading and tag == f"h{self._heading[0]}":
            level, buf = self._heading
            self.headings.append((level, " ".join(buf).strip()))
            self._heading = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._skip:
            if "{" in data:
                self.styles.append(data)
            return
        if self._heading:
            self._heading[1].append(data)
        if data.strip():
            self.text.append(data)


def iter_rules(css: str):
    """Yield (selector, declarations) pairs, descending into @media/@supports."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    i = 0
    while i < len(css):
        brace = css.find("{", i)
        if brace < 0:
            break
        head = css[i:brace].strip()
        depth = 1
        j = brace + 1
        while j < len(css) and depth:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
            j += 1
        body = css[brace + 1 : j - 1]
        if head.startswith("@media") or head.startswith("@supports"):
            yield from iter_rules(body)
        elif head.startswith("@"):
            pass
        else:
            yield head, body
        i = j


def split_top(value: str, sep: str) -> list[str]:
    out, depth, cur = [], 0, []
    for ch in value:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == sep and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur).strip())
    return out


SHADOW_LENGTH = re.compile(r"^-?[\d.]+(?:px|rem|em|%|pt|vw|vh)?$")
ZERO_LENGTHS = {"0", "0px", "0%", "0rem", "0em", "0pt", "0vw", "0vh"}


def blurred_layers(value: str) -> list[str]:
    """Shadow layers with a non-zero blur radius; a hard offset shadow has none."""
    hits = []
    for layer in split_top(value, ","):
        lengths = [t for t in split_top(layer, " ") if SHADOW_LENGTH.match(t)]
        if len(lengths) >= 3 and lengths[2] not in ZERO_LENGTHS:
            hits.append(layer.strip())
    return hits


def gradient_is_continuous(arg: str) -> bool:
    """True when two adjacent stops of different colors are not at one position."""
    parts = split_top(arg, ",")
    if not parts:
        return False
    first = parts[0]
    if (
        first.startswith("to ")
        or re.match(r"^-?[\d.]+(?:deg|rad|turn|grad)$", first)
        or re.match(r"^(?:circle|ellipse|closest|farthest|at\s)", first)
        or first.startswith("in ")
    ):
        parts = parts[1:]
    stops: list[tuple[str, str]] = []
    for part in parts:
        tokens = split_top(part, " ")
        if not tokens:
            continue
        color, positions = tokens[0], tokens[1:]
        for pos in positions or ["auto"]:
            stops.append((color, pos.replace(" ", "")))
    for (c1, p1), (c2, p2) in zip(stops, stops[1:]):
        if c1 != c2 and p1 != p2:
            return True
    return False


def check_css(css: str, report) -> None:
    soft, clipped, glass, gradient, radius = [], [], [], [], []
    for selector, body in iter_rules(css):
        decls: dict[str, str] = {}
        for chunk in split_top(body, ";"):
            if ":" in chunk:
                prop, _, value = chunk.partition(":")
                decls[prop.strip().lower()] = value.strip()
        if not decls:
            continue
        shadow = decls.get("box-shadow")
        for prop in ("box-shadow", "text-shadow"):
            value = decls.get(prop)
            if not value or value == "none":
                continue
            for layer in blurred_layers(value):
                soft.append(f"{selector} {{ {prop}: {layer} }}")
        if "backdrop-filter" in decls:
            glass.append(f"{selector} {{ backdrop-filter }}")
        if re.search(r"blur\(|drop-shadow\(", decls.get("filter", "")):
            glass.append(f"{selector} {{ filter: {decls['filter']} }}")
        if "clip-path" in decls:
            has_border = any(
                k.startswith("border") and "radius" not in k and re.search(r"[1-9]", v)
                for k, v in decls.items()
            )
            if has_border or (shadow and shadow != "none"):
                clipped.append(f"{selector} {{ clip-path + border/shadow }}")
        for prop in ("background", "background-image"):
            for match in re.finditer(r"(?:repeating-)?(?:linear|radial|conic)-gradient\(", decls.get(prop, "")):
                start = match.end() - 1
                depth, j = 0, start
                while j < len(decls[prop]):
                    if decls[prop][j] == "(":
                        depth += 1
                    elif decls[prop][j] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                arg = decls[prop][start + 1 : j]
                if gradient_is_continuous(arg):
                    gradient.append(f"{selector} {{ {prop}: {match.group(0)}{arg[:60]} }}")
        for prop in ("border-radius", "border-top-left-radius", "border-top-right-radius",
                     "border-bottom-left-radius", "border-bottom-right-radius"):
            if prop in decls and decls[prop] not in ("0", "0px", "50%", "none"):
                radius.append(f"{selector} {{ {prop}: {decls[prop]} }}")

    if soft:
        report.add("error", "material", f"{len(soft)} soft shadow or glow layer(s) — §2.4 bans them", soft[:8])
    if glass:
        report.add("error", "material", f"{len(glass)} glass/blur effect(s) — §2.4 bans them", glass[:8])
    if clipped:
        report.add("error", "material", f"{len(clipped)} clip-path rule(s) also carry border/shadow", clipped[:8])
    if gradient:
        report.add("error", "material", f"{len(gradient)} continuous gradient(s) — use hard stops", gradient[:8])
    if radius:
        report.add("warn", "material", f"{len(radius)} rounded corner(s) — circles and 0 only", radius[:8])
    if not (soft or glass or clipped or gradient or radius):
        report.add("ok", "material", "hard-stop textures, no soft shadow, glass, or rounded cards")


def run_static(path: Path, report) -> None:
    scan = PageScan()
    scan.feed(path.read_text(encoding="utf-8"))

    fatal, soft = [], []
    if not scan.lang:
        fatal.append("missing lang on <html>")
    if not scan.title.strip():
        fatal.append("empty <title>")
    h1 = sum(1 for lvl, _ in scan.headings if lvl == 1)
    if h1 != 1:
        soft.append(f"{h1} <h1> elements (expected 1)")
    levels = [lvl for lvl, _ in scan.headings]
    skips = [f"h{a}→h{b}" for a, b in zip(levels, levels[1:]) if b - a > 1]
    if skips:
        soft.append("heading order skips: " + ", ".join(skips[:5]))
    problems = fatal + soft
    report.add(
        "error" if fatal else ("warn" if soft else "ok"),
        "structure",
        "; ".join(problems) if problems else f"lang={scan.lang}, title, 1 h1, heading order clean",
    )

    dup = sorted(k for k, n in scan.ids.items() if n > 1)
    report.add(
        "error" if dup else "ok",
        "ids",
        f"{len(scan.ids)} ids, {len(dup)} duplicate" if dup else f"{len(scan.ids)} ids, 0 duplicate",
        dup[:10],
    )

    dead = [a for a in scan.anchors if a and a not in scan.ids]
    dead_aria = [f"{attr}={tok}" for attr, tok in scan.aria_refs if tok not in scan.ids]
    report.add(
        "error" if dead or dead_aria else "ok",
        "anchors",
        f"{len(scan.anchors)} internal links, {len(dead) + len(dead_aria)} dead",
        (dead + dead_aria)[:10],
    )

    if scan.imgs_no_alt:
        report.add("error", "alt", f"{len(scan.imgs_no_alt)} <img> without alt", scan.imgs_no_alt[:10])
    else:
        report.add("ok", "alt", "every <img> declares alt")

    if scan.local_css or scan.local_js or scan.remote_js:
        detail = [f"css {h}" for h in scan.local_css] + [f"js {s}" for s in scan.local_js + scan.remote_js]
        report.add("error", "single-file", "external stylesheet or script breaks the no-build contract", detail[:10])
    else:
        report.add("ok", "single-file", "inline CSS and JS only")

    if scan.inline_styles:
        report.add(
            "warn",
            "inline-style",
            f"{len(scan.inline_styles)} inline style attribute(s) — prefer classes",
            [f"<{tag} style=\"{value}\">" for tag, value in scan.inline_styles[:8]],
        )
    else:
        report.add("ok", "inline-style", "0 inline style attributes")

    leaks = []
    text = " ".join(scan.text)
    for name, pattern in META_DISCOURSE:
        for match in re.finditer(pattern, text, flags=re.I):
            start = max(0, match.start() - 18)
            leaks.append(f"{name}: …{text[start:match.end() + 18]}…".replace("\n", " "))
    report.add(
        "warn" if leaks else "ok",
        "meta-discourse",
        f"{len(leaks)} leaked internal phrase(s)" if leaks else "no internal jargon or reader address",
        leaks[:8],
    )

    if scan.svg_no_viewbox:
        report.add("warn", "svg", f"{scan.svg_no_viewbox} <svg> without viewBox")
    if scan.svg_text_small:
        report.add(
            "error",
            "svg",
            f"{len(scan.svg_text_small)} SVG text under 11px",
            [f"{tid or '(text)'} {size}px" for tid, size in scan.svg_text_small[:8]],
        )
    if not scan.svg_no_viewbox and not scan.svg_text_small:
        report.add("ok", "svg", "viewBox present, declared SVG text ≥ 11px")

    if scan.figures and scan.figcaptions < scan.figures:
        report.add("warn", "figures", f"{scan.figures} <figure>, {scan.figcaptions} <figcaption>")

    check_css("\n".join(scan.styles), report)


RENDER_JS = r"""
(function () {
  var done = false;
  function parse(c) {
    var m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    var p = m[1].split(/[,\s\/]+/).filter(Boolean).map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  }
  function lum(c) {
    function f(v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  }
  function over(fg, bg) {
    return { r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 };
  }
  function cr(a, b) { var l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); }
  function bgOf(el) {
    var stack = [];
    for (var e = el; e && e !== document.documentElement; e = e.parentElement) {
      var c = parse(getComputedStyle(e).backgroundColor);
      if (c && c.a > 0) { stack.push(c); if (c.a === 1) break; }
    }
    var base = { r: 255, g: 255, b: 255, a: 1 };
    for (var i = stack.length - 1; i >= 0; i--) base = over(stack[i], base);
    return base;
  }
  function hex(c) {
    return '#' + [c.r, c.g, c.b].map(function (v) { return Math.round(v).toString(16).padStart(2, '0'); }).join('');
  }
  function markBehind(t) {
    var svg = t.ownerSVGElement || t.closest('svg');
    if (!svg) return null;
    var tr = t.getBoundingClientRect();
    var cx = tr.left + tr.width / 2, cy = tr.top + tr.height / 2;
    var marks = [];
    var shapes = svg.querySelectorAll('rect,circle,ellipse,path,polygon,polyline');
    for (var i = 0; i < shapes.length; i++) {
      var s = shapes[i];
      if (!(s.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      var cs = getComputedStyle(s);
      var fill = parse(cs.fill);
      if (!fill) continue;
      var alpha = fill.a * parseFloat(cs.fillOpacity) * parseFloat(cs.opacity);
      if (!(alpha > 0)) continue;
      var r = s.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) continue;
      if (cx < r.left || cx > r.right || cy < r.top || cy > r.bottom) continue;
      marks.push({ r: fill.r, g: fill.g, b: fill.b, a: alpha > 1 ? 1 : alpha });
    }
    return marks;
  }
  function svgTextBg(t) {
    var bg = bgOf(t);
    var marks = markBehind(t) || [];
    for (var i = 0; i < marks.length; i++) bg = over(marks[i], bg);
    return bg;
  }
  function run() {
    if (done) return;
    done = true;
    var vw = document.documentElement.clientWidth;
    var out = {
      vw: vw, scrollW: document.documentElement.scrollWidth,
      scrollH: document.documentElement.scrollHeight,
      overflowX: document.documentElement.scrollWidth - vw,
      wide: [], contrast: [], svgSmall: [], svgOut: [], svgContrast: [], smallText: [],
      deadAnchors: [], dupIds: [], imgNoAlt: 0, errs: window.__verify_errs || [], planes: []
    };
    var ids = {};
    document.querySelectorAll('[id]').forEach(function (e) { ids[e.id] = (ids[e.id] || 0) + 1; });
    out.dupIds = Object.keys(ids).filter(function (k) { return ids[k] > 1; });
    out.deadAnchors = [].map.call(document.querySelectorAll('a[href^="#"]'), function (a) {
      return a.getAttribute('href').slice(1);
    }).filter(function (id) { return id && !document.getElementById(id); });
    out.imgNoAlt = [].filter.call(document.querySelectorAll('img'), function (i) { return !i.hasAttribute('alt'); }).length;
    function cls(e) { return typeof e.className === 'string' ? e.className : (e.getAttribute('class') || ''); }
    function clippedX(el) {
      for (var e = el.parentElement; e && e !== document.documentElement; e = e.parentElement) {
        var o = getComputedStyle(e).overflowX;
        if (o === 'auto' || o === 'scroll' || o === 'hidden' || o === 'clip') return true;
      }
      return false;
    }
    var seen = {}, fallback = [];
    document.querySelectorAll('body *').forEach(function (e) {
      var r = e.getBoundingClientRect();
      if (r.right <= vw + 1 || getComputedStyle(e).position === 'fixed') return;
      var name = cls(e).trim();
      var key = e.tagName.toLowerCase() + (name ? '.' + name.split(/\s+/).join('.') : '');
      var item = { sel: key, l: Math.round(r.left), w: Math.round(r.width), right: Math.round(r.right), clip: clippedX(e) };
      if (item.clip) { if (fallback.length < 8) fallback.push(item); return; }
      if (!seen[key]) { seen[key] = 1; out.wide.push(item); }
    });
    if (!out.wide.length) out.wide = fallback;
    var cseen = {};
    document.querySelectorAll('body *').forEach(function (el) {
      if (el.closest('svg') || el.closest('[aria-hidden="true"]')) return;
      var direct = [].some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim().length; });
      if (!direct) return;
      var cs = getComputedStyle(el);
      var fg = parse(cs.color);
      if (!fg) return;
      var bg = bgOf(el);
      var flat = fg.a < 1 ? over(fg, bg) : fg;
      var size = parseFloat(cs.fontSize);
      var weight = parseInt(cs.fontWeight, 10) || 400;
      var need = (size >= 24 || (size >= 18.66 && weight >= 700)) ? 3 : 4.5;
      var ratio = cr(flat, bg);
      if (ratio < need) {
        var key = el.tagName + '.' + el.className + cs.color + Math.round(size);
        if (cseen[key]) return;
        cseen[key] = 1;
        out.contrast.push({
          sel: el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : ''),
          text: el.textContent.trim().slice(0, 24), fg: hex(flat), bg: hex(bg),
          size: Math.round(size), weight: weight, ratio: Math.round(ratio * 100) / 100, need: need
        });
      }
    });
    document.querySelectorAll('svg text').forEach(function (t) {
      var cs = getComputedStyle(t);
      var fs = parseFloat(cs.fontSize);
      if (fs < 11) out.svgSmall.push({ t: t.textContent.slice(0, 16), fs: Math.round(fs * 10) / 10 });
      var fg = parse(cs.fill);
      if (!fg) return;
      var bg = svgTextBg(t);
      var flat = fg.a < 1 ? over(fg, bg) : fg;
      var need = fs >= 24 ? 3 : 4.5;
      var ratio = cr(flat, bg);
      if (ratio < need) {
        out.svgContrast.push({
          t: t.textContent.slice(0, 16), fg: hex(flat), bg: hex(bg),
          size: Math.round(fs), ratio: Math.round(ratio * 100) / 100, need: need
        });
      }
    });
    var sseen = {};
    document.querySelectorAll('body *').forEach(function (el) {
      if (el.closest('svg')) return;
      var direct = [].some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim().length; });
      if (!direct) return;
      var fs = parseFloat(getComputedStyle(el).fontSize);
      if (fs >= 11) return;
      var key = el.tagName + '.' + el.className + Math.round(fs);
      if (sseen[key]) return;
      sseen[key] = 1;
      out.smallText.push({ sel: el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : ''), text: el.textContent.trim().slice(0, 20), fs: Math.round(fs * 10) / 10 });
    });
    document.querySelectorAll('svg').forEach(function (s, i) {
      var vb = s.viewBox && s.viewBox.baseVal;
      if (!vb || !vb.width) return;
      s.querySelectorAll('text').forEach(function (t) {
        var bb = t.getBBox();
        if (bb.x < -1 || bb.y < -1 || bb.x + bb.width > vb.width + 1 || bb.y + bb.height > vb.height + 1) {
          out.svgOut.push({ svg: i, t: t.textContent.slice(0, 16) });
        }
      });
    });
    var ground = hex(bgOf(document.body));
    function selOf(el) {
      return el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '');
    }
    function planeOf(el) {
      if (el.closest('svg')) return null;
      var cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.display.indexOf('inline') === 0) return null;
      var c = parse(cs.backgroundColor);
      if (!c || c.a < 1) return null;
      var r = el.getBoundingClientRect();
      if (r.height < 48 || r.width < 120) return null;
      return hex(c);
    }
    function between(el) {
      var cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.position === 'absolute' || cs.position === 'fixed') return false;
      return el.getBoundingClientRect().height > 8;
    }
    document.querySelectorAll('body *').forEach(function (p) {
      if (p.closest('svg')) return;
      var pd = getComputedStyle(p).display;
      if (pd.indexOf('grid') > -1 || pd.indexOf('flex') > -1) return;
      var prev = null, prevEl = null;
      [].forEach.call(p.childNodes, function (n) {
        if (n.nodeType === 3) { if (n.textContent.trim()) { prev = null; prevEl = null; } return; }
        if (n.nodeType !== 1) return;
        var bg = planeOf(n);
        if (bg) {
          if (prev && prev === bg && bg !== ground) out.planes.push({ a: selOf(prevEl), b: selOf(n), bg: bg });
          prev = bg; prevEl = n;
        } else if (between(n)) { prev = null; prevEl = null; }
      });
    });
    var pre = document.getElementById('__verify_out__') || document.body.appendChild(document.createElement('pre'));
    pre.id = '__verify_out__';
    pre.textContent = JSON.stringify(out);
  }
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(run); setTimeout(run, 3000); } else { run(); }
})();
"""


def find_chrome(explicit: str | None) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() or shutil.which(explicit) else None
    env = os.environ.get("CHROME")
    if env:
        return env
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def chrome_base(chrome: str, profile: str, width: int, height: int, budget: int = 4000) -> list[str]:
    args = [
        chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-color-profile=srgb", f"--virtual-time-budget={budget}",
        f"--user-data-dir={profile}", f"--window-size={width},{height}",
    ]
    if os.geteuid() == 0 or os.environ.get("NOESIS_CHROME_NO_SANDBOX"):
        args.append("--no-sandbox")
    return args


MIN_WINDOW = 500


def harness(target: str, width: int, height: int, mirror: bool, anchor: str | None = None) -> str:
    """Chrome clamps its window to 500px, so narrow viewports run inside an iframe."""
    bridge = ""
    if mirror:
        bridge = """
<script>
var f = document.getElementById('f');
function mirror() {
  var src = f.contentDocument && f.contentDocument.getElementById('__verify_out__');
  if (!src) return false;
  var pre = document.getElementById('__verify_out__') || document.body.appendChild(document.createElement('pre'));
  pre.id = '__verify_out__';
  pre.textContent = src.textContent;
  return true;
}
f.onload = function () { var n = 0; (function tick() { if (mirror() || ++n > 80) return; setTimeout(tick, 100); })(); };
</script>"""
    elif anchor:
        bridge = f"""
<script>
var f = document.getElementById('f');
f.onload = function () {{
  var w = f.contentWindow, el = f.contentDocument.getElementById({json.dumps(anchor)});
  if (el) w.scrollTo({{ top: el.getBoundingClientRect().top + w.scrollY - 40, behavior: 'instant' }});
}};
</script>"""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;background:#808080}}iframe{{border:0;display:block;width:{width}px;height:{height}px;background:#fff}}</style>
</head><body><iframe id="f" src="{target}"></iframe>{bridge}</body></html>"""


ERROR_GUARD = (
    "<script>window.__verify_errs=[];"
    "window.addEventListener('error',function(e){window.__verify_errs.push("
    "(e.message||'error')+(e.filename?' @'+e.filename.split('/').pop()+':'+e.lineno:''));});"
    "window.addEventListener('unhandledrejection',function(e){window.__verify_errs.push("
    "'unhandled rejection: '+((e.reason&&e.reason.message)||e.reason));});</script>"
)


def injected_copy(path: Path, tmp: Path) -> Path:
    source = path.read_text(encoding="utf-8")
    script = f"<script>{RENDER_JS}</script>"
    head = re.search(r"<meta[^>]*charset[^>]*>", source, re.I) or re.search(r"<head[^>]*>", source, re.I)
    if head:
        source = source[: head.end()] + ERROR_GUARD + source[head.end() :]
    else:
        source = ERROR_GUARD + source
    if "</body>" in source:
        source = source.replace("</body>", script + "</body>", 1)
    else:
        source += script
    target = tmp / path.name
    target.write_text(source, encoding="utf-8")
    return target


def rendered_audit(path: Path, chrome: str, width: int, tmp: Path) -> dict:
    profile = tempfile.mkdtemp(prefix="noesis-chrome-")
    copy = injected_copy(path, tmp)
    try:
        if width >= MIN_WINDOW:
            cmd = chrome_base(chrome, profile, width, 1000) + ["--dump-dom", copy.resolve().as_uri()]
        else:
            wrapper = tmp / "harness.html"
            wrapper.write_text(harness(copy.resolve().as_uri(), width, 1000, mirror=True), encoding="utf-8")
            cmd = chrome_base(chrome, profile, MIN_WINDOW, 1000, budget=12000) + [
                "--allow-file-access-from-files", "--dump-dom", wrapper.resolve().as_uri(),
            ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    match = re.search(r'<pre id="__verify_out__">(.*?)</pre>', proc.stdout, re.S)
    if not match:
        raise RuntimeError("rendered audit produced no output: " + (proc.stderr or "")[-300:])
    return json.loads(html.unescape(match.group(1)))


def screenshot(path: Path, chrome: str, width: int, height: int, out: Path, anchor: str | None = None) -> None:
    profile = tempfile.mkdtemp(prefix="noesis-chrome-")
    workdir = Path(tempfile.mkdtemp(prefix="noesis-shot-"))
    try:
        if width >= MIN_WINDOW and not anchor:
            cmd = chrome_base(chrome, profile, width, height) + [
                f"--screenshot={out}", path.resolve().as_uri(),
            ]
        else:
            wrapper = workdir / "shot.html"
            wrapper.write_text(
                harness(path.resolve().as_uri(), width, height, mirror=False, anchor=anchor),
                encoding="utf-8",
            )
            cmd = chrome_base(chrome, profile, max(width, MIN_WINDOW), height, budget=8000) + [
                "--allow-file-access-from-files", f"--screenshot={out}", wrapper.resolve().as_uri(),
            ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(workdir, ignore_errors=True)
    if not out.exists():
        raise RuntimeError(f"screenshot failed: {out}")


def report_rendered(data: dict, report) -> None:
    width = data["vw"]
    tag = f"rendered@{width}"
    if data["overflowX"] > 0:
        report.add(
            "error", tag,
            f"horizontal overflow {data['overflowX']}px",
            [f"{w['sel']} left {w['l']}px width {w['w']}px right {w['right']}px" + (" (inside a scroller)" if w.get("clip") else "") for w in data["wide"][:8]],
        )
    else:
        report.add("ok", tag, f"no horizontal overflow (scrollW {data['scrollW']}px)")

    if data["contrast"]:
        report.add(
            "error", tag,
            f"{len(data['contrast'])} contrast violation(s) — §2.2",
            [
                f"{c['sel']} \"{c['text']}\" {c['fg']} on {c['bg']} {c['size']}px/{c['weight']} → {c['ratio']}:1 (need {c['need']})"
                for c in data["contrast"][:12]
            ],
        )
    else:
        report.add("ok", tag, "contrast clean (4.5:1 text, 3:1 large text)")

    problems = []
    if data["dupIds"]:
        problems.append(f"duplicate ids {data['dupIds'][:5]}")
    if data["deadAnchors"]:
        problems.append(f"dead anchors {data['deadAnchors'][:5]}")
    if data["imgNoAlt"]:
        problems.append(f"{data['imgNoAlt']} img without alt")
    if data["svgSmall"]:
        problems.append(f"SVG text under 11px {[s['fs'] for s in data['svgSmall'][:4]]}")
    if data["svgOut"]:
        problems.append(f"SVG text outside viewBox {[s['t'] for s in data['svgOut'][:4]]}")
    report.add("error" if problems else "ok", tag, "; ".join(problems) if problems else "ids, anchors, alt, SVG geometry clean")

    if data.get("errs"):
        report.add("error", tag, f"{len(data['errs'])} script error(s)", data["errs"][:8])

    if data.get("svgContrast"):
        report.add(
            "warn", tag,
            f"{len(data['svgContrast'])} SVG text contrast candidate(s) — no opaque mark resolves behind the text",
            [
                f"\"{c['t']}\" {c['fg']} on {c['bg']} {c['size']}px → {c['ratio']}:1 (need {c['need']})"
                for c in data["svgContrast"][:8]
            ],
        )
    if data.get("smallText"):
        report.add(
            "warn", tag,
            f"{len(data['smallText'])} text below 11px",
            [f"{s['sel']} \"{s['text']}\" {s['fs']}px" for s in data["smallText"][:8]],
        )
    if data.get("planes"):
        report.add(
            "warn", tag,
            f"{len(data['planes'])} adjacent block(s) on the same plane — §3.8",
            [f"{p['a']} + {p['b']} both {p['bg']}" for p in data["planes"][:8]],
        )


class Report:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str, list[str]]] = []

    def add(self, status: str, name: str, summary: str, details=()) -> None:
        self.items.append((status, name, summary, list(details)))

    @property
    def errors(self) -> int:
        return sum(1 for status, *_ in self.items if status == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for status, *_ in self.items if status == "warn")

    def render(self) -> str:
        lines = []
        for status, name, summary, details in self.items:
            mark = {"ok": "ok  ", "warn": "warn", "error": "ERR "}[status]
            lines.append(f"  {mark} {name:<14} {summary}")
            for detail in details:
                lines.append(f"         · {detail}")
        lines.append(f"  {self.errors} error(s), {self.warnings} warning(s)")
        return "\n".join(lines)

    def as_json(self) -> str:
        return json.dumps(
            [{"status": s, "check": n, "summary": m, "details": d} for s, n, m, d in self.items],
            ensure_ascii=False, indent=1,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("page", type=Path)
    parser.add_argument("--static-only", action="store_true", help="skip every browser-backed check")
    parser.add_argument("--widths", default="1440,390", help="rendered viewport widths")
    parser.add_argument("--shots", type=Path, help="write full-page screenshots into this directory")
    parser.add_argument("--at", action="extend", nargs="*", default=[], help="ids to capture as viewport shots (needs --shots)")
    parser.add_argument("--chrome", help="path to a Chrome/Chromium binary")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()

    if not args.page.is_file():
        print(f"not a file: {args.page}", file=sys.stderr)
        return 2

    report = Report()
    run_static(args.page, report)

    if not args.static_only:
        chrome = find_chrome(args.chrome)
        if not chrome:
            report.add("warn", "rendered", "no Chrome found — rendered checks skipped")
        else:
            widths = [int(w) for w in args.widths.split(",") if w.strip()]
            heights: dict[int, int] = {}
            with tempfile.TemporaryDirectory() as tmp_name:
                tmp = Path(tmp_name)
                for width in widths:
                    try:
                        data = rendered_audit(args.page, chrome, width, tmp)
                    except Exception as exc:  # noqa: BLE001 - report and continue
                        report.add("error", f"rendered@{width}", f"audit failed: {exc}")
                        continue
                    heights[data["vw"]] = data["scrollH"]
                    report_rendered(data, report)
                if args.shots:
                    args.shots.mkdir(parents=True, exist_ok=True)
                    for width, height in heights.items():
                        tall = min(max(height, 900), 16000)
                        out = args.shots / f"page-{width}.png"
                        try:
                            screenshot(args.page, chrome, width, tall, out)
                            frame = "" if width >= MIN_WINDOW else " in a 500px frame"
                            capped = " capped at 16000" if height > 16000 else ""
                            report.add("ok", "shots", f"{out} ({width}x{tall}{frame}{capped})")
                        except Exception as exc:  # noqa: BLE001
                            report.add("warn", "shots", f"{width}px screenshot failed: {exc}")
                    anchor_width = next((w for w in heights if w >= MIN_WINDOW), None)
                    if args.at and anchor_width is None:
                        report.add("warn", "shots", "viewport shots need a width of at least 500px")
                    for anchor in args.at if anchor_width else []:
                        out = args.shots / f"at-{anchor}.png"
                        try:
                            screenshot(args.page, chrome, anchor_width, 1000, out, anchor=anchor)
                            report.add("ok", "shots", f"{out} (@{anchor}, {anchor_width}px)")
                        except Exception as exc:  # noqa: BLE001
                            report.add("warn", "shots", f"@{anchor} screenshot failed: {exc}")

    if args.json:
        print(report.as_json())
    else:
        print(f"verify.py — {args.page}")
        print(report.render())
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
