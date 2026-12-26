import urllib.request
import re
import sys
import time

BASE = "https://web.archive.org/web/20260121195511/https://www.sg-reutlingen.de/"

PAGES = {
    "Verein": [
        ("Verein - Allgemein", "der-verein/verein"),
        ("Vorstand", "der-verein/gremien/vorstand"),
        ("Hauptausschuss", "der-verein/gremien/sg-hauptausschuss"),
        ("Mitgliedschaft", "der-verein/sg-reutlingen-mitglied-werden"),
        ("Anfahrt", "der-verein/anfahrt"),
        ("Kontakt Hauptverein", "der-verein/kontakt-hauptverein"),
        ("Impressum", "der-verein/impressum"),
        ("Datenschutz", "der-verein/impressum/datenschutz"),
    ],
    "Badminton": [
        ("Wir ueber uns", "badminton-sg-reutlingen/wir-ueber-uns"),
        ("Trainingszeiten", "badminton-sg-reutlingen/badminton-trainingszeiten"),
        ("Kontakt", "badminton-sg-reutlingen/kontakt-badminton"),
    ],
    "Fussball": [
        ("Abteilungsleitung", "fussball/abteilungsleitung"),
        ("Aktive - Trainingszeiten", "fussball/fussball-sg-reutlingen-aktive-mannschaft/trainingszeiten"),
        ("AH - Trainingszeiten", "fussball/ah-fussball/fussball-ah-training"),
        ("Jugend - Trainingszeiten", "fussball/sg-reutlingen-fussball-jugend/fussball-jugend-trainingszeiten"),
        ("Jugend - Trainer", "fussball/sg-reutlingen-fussball-jugend/jugendleitung-kontakt"),
        ("Kontakt", "fussball/fussball-kontakt"),
    ],
    "Gorodki": [
        ("Wir ueber uns", "gorodki-sg-reutlingen/gorodki-wir-ueber-uns"),
        ("Trainingszeiten", "gorodki-sg-reutlingen/gorodki-wir-ueber-uns/gorodki-trainingszeiten"),
        ("Kontakt", "gorodki-sg-reutlingen/kontakt-gorodki"),
    ],
    "Jedermann": [
        ("Wir ueber uns", "jedermann-sport-sg-reutlingen/jedermann-sport-wir-ueber-uns"),
        ("Kontakt", "jedermann-sport-sg-reutlingen/jedermann-kontakt"),
    ],
    "Tennis": [
        ("Wir ueber uns", "tennis-sg-reutlingen/tennis-wir-ueber-uns"),
        ("Trainingszeiten", "tennis-sg-reutlingen/tennis-wir-ueber-uns/trainingszeiten"),
        ("Clubheimordnung", "tennis-sg-reutlingen/tennis-wir-ueber-uns/clubheimordnung"),
        ("Vermietung Clubheim", "tennis-sg-reutlingen/tennis-wir-ueber-uns/vermietung-clubheim"),
        ("Kontakt", "tennis-sg-reutlingen/kontakt-tennis"),
    ],
    "Volleyball": [
        ("Aktuelles", "volleyball-sg-reutlingen/volleyball-aktuelles"),
        ("Kontakt", "volleyball-sg-reutlingen/volleyball-kontakt"),
    ],
}

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: {e}"

def extract_content(html):
    html = re.sub(r'<!-- BEGIN WAYBACK TOOLBAR INSERT -->.*?<!-- END WAYBACK TOOLBAR INSERT -->', '', html, flags=re.DOTALL)

    content = ""
    m = re.search(r'<div[^>]*class="item-page[^"]*"[^>]*>(.*?)</div>\s*</main>', html, re.DOTALL)
    if m:
        content = m.group(1)
    else:
        m = re.search(r'<main[^>]*id="content"[^>]*>(.*?)</main>', html, re.DOTALL)
        if m:
            content = m.group(1)
        else:
            m = re.search(r'</header>(.*?)<footer', html, re.DOTALL)
            if m:
                content = m.group(1)

    if not content:
        return "(no content found)"

    return clean_html(content)

def clean_html(content):
    content = re.sub(r'<br\s*/?>', '\n', content)
    content = re.sub(r'</?p[^>]*>', '\n', content)
    content = re.sub(r'<h[1-6][^>]*>', '\n### ', content)
    content = re.sub(r'</h[1-6]>', '\n', content)
    content = re.sub(r'<li[^>]*>', '- ', content)
    content = re.sub(r'</li>', '\n', content)
    content = re.sub(r'<tr[^>]*>', '', content)
    content = re.sub(r'</tr>', '\n', content)
    content = re.sub(r'<t[dh][^>]*>', ' | ', content)
    content = re.sub(r'</t[dh]>', '', content)
    def replace_link(m):
        href = m.group(1)
        text = re.sub(r'<[^>]+>', '', m.group(2))
        if 'mailto:' in href:
            return text + ' (' + href.replace('mailto:', '') + ')'
        if 'tel:' in href:
            return text + ' (' + href.replace('tel:', '') + ')'
        return text
    content = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', replace_link, content, flags=re.DOTALL)
    content = re.sub(r'<img[^>]*alt="([^"]*)"[^>]*/?\s*>', r'[Bild: \1]', content)
    content = re.sub(r'<[^>]+>', '', content)
    content = content.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#160;', ' ')
    content = re.sub(r'\n\s*\n\s*\n+', '\n\n', content)
    content = re.sub(r'[ \t]+', ' ', content)
    return content.strip()

output = []
total = sum(len(pages) for pages in PAGES.values())
done = 0

for department, pages in PAGES.items():
    output.append(f"\n# {department}\n")
    for title, path in pages:
        done += 1
        url = BASE + path
        sys.stderr.write(f"[{done}/{total}] Fetching {title}...\n")
        sys.stderr.flush()
        html = fetch(url)
        if html.startswith("ERROR:"):
            output.append(f"\n## {title}\n\n{html}\n")
        else:
            text = extract_content(html)
            output.append(f"\n## {title}\n\n{text}\n")
        time.sleep(0.3)

result = "\n".join(output)
with open("/home/hschrinn/work/SG-website/scraped-content/all-content.md", "w") as f:
    f.write(result)

print(f"Done! Scraped {total} pages.")
