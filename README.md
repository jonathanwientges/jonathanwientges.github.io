# Personal academic website

## Editing content (no code needed)

1. Go to <https://app.pagescms.org> and sign in with GitHub.
2. Open this repository. On the left you'll see:
   - **Profile**: intro text, portrait, interests, links, contact text
   - **Projects**: one entry per project, each with resources (links) and free *page content* blocks
   - **Talks & publications**: one list of talks, posters, preprints, papers and news
   - **Measures**: e.g. BASES
   - **Free pages**: any extra page (e.g. Teaching); switch on "Show in menu" to add it to the navigation
3. Save. The site rebuilds automatically and is live about a minute later.

### Page content blocks
Every project, measure and free page is a stack of blocks you can add, reorder and delete:
**Text**, **Image / figure**, **Interactive graphic** (an HTML file, e.g. exported from R with
`htmlwidgets::saveWidget()`), **Video** and **Quote**.

### Things to know
- **Topics:** a project's topics must be spelled exactly like the interests in *Profile*.
- **Talks on project pages:** set "Related project" to the project's file name (e.g. `cooperation`)
  and the talk appears on that project page automatically.
- **Short links:** a project with short link `coop` is reachable at `yoursite/coop` — handy for QR codes.
- **Empty fields simply don't appear** on the site.

## Where things are
```
content/site.yml        Profile and site settings
content/projects/       one Markdown file per project
content/outputs.yml     talks, posters, papers, news
content/measures/       one file per measure (e.g. BASES)
content/pages/          free pages
media/                  images, PDFs, interactive HTML figures
templates/, static/     layout and design (rarely needs changes)
build.py                turns content into the website (runs on GitHub)
.pages.yml              defines the editing forms
```

## Building locally (optional)
```bash
pip install -r requirements.txt
python build.py
python -m http.server -d _site 8000   # then open http://localhost:8000
```
