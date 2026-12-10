#!/usr/bin/env python3
"""Build the website: content/ (Markdown + YAML) -> _site/ (plain HTML).

Run locally:   python build.py
GitHub runs this automatically on every push (see .github/workflows/deploy.yml).
You never need to touch this file to edit content.
"""
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "_site"

# Order matters: this is the order used for sorting and filtering.
STATUSES = ["Idea", "Planning", "Data collection", "Presentation", "Paper in preparation",
            "Under review", "Published", "Measure", "Side project"]
OUTPUT_TYPES = {"talk": "Talk", "poster": "Poster", "paper": "Journal article",
                "preprint": "Preprint", "chapter": "Book chapter", "news": "News"}

warnings = []


def slugify(text):
    text = str(text).lower().strip()
    text = re.sub(r"[äÄ]", "ae", text)
    text = re.sub(r"[öÖ]", "oe", text)
    text = re.sub(r"[üÜ]", "ue", text)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def md(text):
    """Markdown (or HTML from the editor) -> HTML."""
    if not text:
        return ""
    text = str(text).strip()
    if text.startswith("<"):
        return text
    return markdown.markdown(text, extensions=["extra", "sane_lists", "smarty"])


def md_inline(text):
    html = md(text)
    return re.sub(r"^<p>(.*)</p>$", r"\1", html, flags=re.S)


def as_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if value:
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                return dt.datetime.strptime(str(value), fmt).date()
            except ValueError:
                pass
    return None


def month_year(value):
    d = as_date(value)
    return d.strftime("%b %Y") if d else ""


# ---------- BibTeX (built from the fields in outputs.yml) ----------
TEX_CHARS = {"ä": '{\\"a}', "ö": '{\\"o}', "ü": '{\\"u}', "Ä": '{\\"A}', "Ö": '{\\"O}', "Ü": '{\\"U}',
             "ß": "{\\ss}", "é": "{\\'e}", "è": "{\\`e}", "&": "\\&", "%": "\\%", "–": "--", "—": "---", "«": "``", "»": "''", "„": ",,", "“": "``", "”": "''"}
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def tex(text):
    return "".join(TEX_CHARS.get(c, c) for c in str(text or ""))


def bib_authors(text):
    """'Wientges, J., Herrmann, C., & Perren, S.' -> 'Wientges, J. and Herrmann, C. and Perren, S.'"""
    parts = [p.strip(" ,&") for p in re.split(r",\s*&\s*|\s+&\s+|(?<=\.),\s*", str(text or "")) if p.strip(" ,&")]
    return " and ".join(parts)


def bibtex(o, used_keys):
    if o.get("bibtex"):
        return str(o["bibtex"]).strip()
    d = o.get("date_obj")
    first = re.split(r"[ ,]", str(o.get("authors") or "anon").strip())[0]
    word = next((w for w in re.findall(r"[A-Za-zÄÖÜäöüß]+", str(o.get("title") or "")) if len(w) > 3), "x")
    key = slugify(first).replace("-", "") + (str(d.year) if d else "") + slugify(word).replace("-", "")
    base, n = key, 0
    while key in used_keys:
        n += 1
        key = base + "abcdefghij"[n - 1]
    used_keys.add(key)
    doi = o.get("doi") or next((re.sub(r"^https?://(dx\.)?doi\.org/", "", l.get("url", ""))
                                for l in o.get("links") or [] if "doi.org/" in (l.get("url") or "")), None)
    t = o.get("type")
    kind = {"paper": "article", "chapter": "incollection"}.get(t, "misc")
    f = [("author", tex(bib_authors(o.get("authors")))), ("title", "{" + tex(o.get("title")) + "}")]
    if kind == "article":
        f.append(("journal", tex(o.get("venue"))))
    elif kind == "incollection":
        f.append(("booktitle", tex(o.get("venue"))))
    elif o.get("venue"):
        f.append(("howpublished", tex(o["venue"] + (", " + o["place"] if o.get("place") else ""))))
    if t in ("talk", "poster", "preprint"):
        f.append(("note", {"talk": "Talk", "poster": "Poster", "preprint": "Preprint"}[t]))
    if d:
        f.append(("year", str(d.year)))
        if t in ("talk", "poster"):
            f.append(("month", MONTHS[d.month - 1]))
    if doi and t in ("paper", "preprint", "chapter"):
        f.append(("doi", doi))
    lines = ",\n".join(f"  {k:<12} = {{{v}}}" if not (k == "month") else f"  {k:<12} = {v}" for k, v in f if v)
    return f"@{kind}{{{key},\n{lines}\n}}"


def read_entry(path):
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.S)
    data, body = ({}, raw) if not match else (yaml.safe_load(match.group(1)) or {}, match.group(2))
    data["body"] = body.strip()
    data["slug"] = path.stem
    return data


def load_collection(name):
    folder = CONTENT / name
    items = [read_entry(p) for p in sorted(folder.glob("*.md"))] if folder.exists() else []
    return [i for i in items if not i.get("hidden")]


def load_yaml(name, default):
    path = CONTENT / name
    if not path.exists():
        return default
    return yaml.safe_load(path.read_text(encoding="utf-8")) or default


def main():
    site = load_yaml("site.yml", {})
    interests = [{"name": i, "slug": slugify(i)} for i in site.get("interests", [])]
    known = {i["name"].lower() for i in interests}

    projects = load_collection("projects")
    for p in projects:
        p["url"] = f"/projects/{p['slug']}/"
        p["tags"] = [{"name": t, "slug": slugify(t)} for t in (p.get("interests") or [])]
        for t in p["tags"]:
            if t["name"].lower() not in known:
                warnings.append(f"Project '{p['slug']}': interest '{t['name']}' is not in site.yml")
        if p.get("status") and p["status"] not in STATUSES:
            warnings.append(f"Project '{p['slug']}': unknown status '{p['status']}'")
        p["status_rank"] = STATUSES.index(p["status"]) if p.get("status") in STATUSES else -1
    projects.sort(key=lambda p: (p.get("order") or 99, p.get("title", "")))

    outputs = load_yaml("outputs.yml", [])
    for o in outputs:
        o["date_obj"] = as_date(o.get("date"))
        o["type_label"] = OUTPUT_TYPES.get(o.get("type"), (o.get("type") or "").title())
        o["project_obj"] = next((p for p in projects if p["slug"] == o.get("project")), None)
    outputs.sort(key=lambda o: o["date_obj"] or dt.date.min, reverse=True)
    used_keys = set()  # papers and preprints get the plain key (e.g. wientges2025novel), talks a suffix
    for o in sorted(outputs, key=lambda o: o.get("type") not in ("paper", "preprint", "chapter")):
        if o.get("type") != "news":
            o["bibtex_text"] = bibtex(o, used_keys)
    for p in projects:
        p["outputs"] = [o for o in outputs if o.get("project") == p["slug"]]

    research = load_collection("research")
    research.sort(key=lambda r: (r.get("order") or 99, r.get("title", "")))
    for r in research:
        r["url"] = f"/research/{r['slug']}/"
    by_slug = {}
    for r in research:
        for key in (r["slug"], str(r.get("title", ""))):
            by_slug[key.strip().lower()] = r
    for r in research:
        r["parent"] = by_slug.get(str(r.get("part_of") or "").strip().lower())
        r["children"] = [c for c in research if c.get("part_of") == r["slug"]]
        r["studies"] = [p for p in projects if by_slug.get(str(p.get("research_project") or "").strip().lower()) is r]
    for p in projects:
        p["research_obj"] = by_slug.get(str(p.get("research_project") or "").strip().lower())
        if p.get("research_project") and not p["research_obj"]:
            warnings.append(f"Project '{p['slug']}': research project '{p['research_project']}' not found")

    measures = load_collection("measures")
    measures.sort(key=lambda i: (i.get("order") or 99, i.get("title", "")))
    for m in measures:
        m["url"] = f"/measures/{m['slug']}/"
    pages = load_collection("pages")
    for pg in pages:
        pg["url"] = f"/{pg['slug']}/"
    menu = []
    if research:
        menu.append({"label": site.get("research_menu_label") or "Research projects", "url": "/research/"})
    menu.append({"label": "Publications", "url": "/publications/"})
    if load_yaml("highlights.yml", []):
        menu.append({"label": "Recent highlights", "url": "/#highlights"})
    if measures:
        menu.append({"label": "Measures", "url": "/measures/"})
    for pg in sorted([p for p in pages if p.get("in_menu")], key=lambda p: p.get("menu_order") or 99):
        menu.append({"label": pg.get("menu_label") or pg["title"], "url": pg["url"]})
    menu.append({"label": "Contact", "url": "/#contact"})

    own_names = [n for n in site.get("author_names", []) if n]

    def authors(text):
        html = str(text or "")
        html = html.replace("&", "&amp;").replace("<", "&lt;")
        for n in own_names:
            html = html.replace(n, f"<strong>{n}</strong>")
        return html

    env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                      autoescape=select_autoescape(["html"]))
    env.filters.update(md=md, md_inline=md_inline, month_year=month_year,
                       authors=authors, slugify=slugify)
    env.globals.update(site=site, menu=menu, interests=interests, year=dt.date.today().year,
                       build_id=dt.datetime.now().strftime("%Y%m%d%H%M%S"),
                       youtube_id=lambda u: (re.search(r"(?:v=|youtu\.be/|embed/)([\w-]{11})", u or "") or [None, None])[1])

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    own_hosts = {h for h in [(site.get("domain") or "").strip().lower()] if h}

    def new_tab_links(html):
        """Links that leave the site (and PDFs) open in a new tab; links within the site stay in the same tab."""
        def fix(m):
            tag, href = m.group(0), m.group(1)
            h = href.lower()
            host = re.sub(r"^https?://", "", h).split("/")[0]
            leaves = h.startswith(("http://", "https://")) and host.removeprefix("www.") not in own_hosts
            if not (leaves or h.split("?")[0].split("#")[0].endswith(".pdf")) or "target=" in tag:
                return tag
            tag = tag[:-1] + ' target="_blank">'
            if "rel=" not in tag:
                tag = tag[:-1] + ' rel="noopener">'
            return tag
        return re.sub(r'<a\b[^>]*?\bhref="([^"]*)"[^>]*>', fix, html)

    def render(template, path, **ctx):
        target = OUT / path / "index.html" if not path.endswith(".html") else OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_tab_links(env.get_template(template).render(**ctx)), encoding="utf-8")

    highlights = load_yaml("highlights.yml", [])
    for h in highlights:
        h["date_obj"] = as_date(h.get("date"))
        h["project_obj"] = next((p for p in projects if p["slug"] == h.get("project")), None)
    highlights.sort(key=lambda h: h["date_obj"] or dt.date.min, reverse=True)

    featured = [p for p in projects if p.get("featured", True)][:6]  # home grid: 3 x 2 tiles
    render("home.html", "", projects=featured, measures=measures,
           highlights=highlights[: site.get("highlights_on_home") or 5], page_id="home")
    render("news.html", "news", highlights=highlights, page_id="news")
    render("projects.html", "projects", projects=projects, statuses=STATUSES, page_id="projects")
    for p in projects:
        others = [q for q in projects if q is not p and {t["slug"] for t in q["tags"]} & {t["slug"] for t in p["tags"]}]
        render("project.html", f"projects/{p['slug']}", project=p, related=others[:3], page_id="projects")
        if p.get("short_link"):
            short = slugify(p["short_link"])
            render("redirect.html", short, target=p["url"])

    type_counts = {}
    for o in outputs:
        if o.get("type") != "news":
            type_counts[o["type_label"]] = type_counts.get(o["type_label"], 0) + 1
    pubs = [o for o in outputs if o.get("type") != "news"]
    render("publications.html", "publications", outputs=pubs, type_counts=type_counts, page_id="publications")
    (OUT / "publications" / "publications.bib").write_text(
        "\n\n".join(o["bibtex_text"] for o in pubs) + "\n", encoding="utf-8")
    if measures:
        render("measures.html", "measures", measures=measures, page_id="measures")
        for m in measures:
            render("measure.html", f"measures/{m['slug']}", m=m, page_id="measures")
        render("redirect.html", "instruments", target="/measures/")  # old address
    if research:
        render("research.html", "research", research=research, page_id="research")
        for r in research:
            render("research_project.html", f"research/{r['slug']}", rp=r, page_id="research")
    for pg in pages:
        render("page.html", pg["slug"], page=pg, page_id=pg["slug"])
    render("404.html", "404.html", page_id="404")

    shutil.copytree(ROOT / "static", OUT / "static")
    if (ROOT / "media").exists():
        shutil.copytree(ROOT / "media", OUT / "media")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n" if site.get("draft") else "User-agent: *\nAllow: /\n")
    if site.get("domain"):
        (OUT / "CNAME").write_text(site["domain"].strip() + "\n")

    print(f"Built {len(projects)} projects, {len(outputs)} outputs, {len(pages)} pages -> {OUT}")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
