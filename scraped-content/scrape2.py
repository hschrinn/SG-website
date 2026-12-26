import subprocess
import re
import sys
import time

BASE = "https://web.archive.org/web/20260121195511/https://www.sg-reutlingen.de/"

PAGES = [
    ("Badminton", "Trainingszeiten", "badminton-sg-reutlingen/badminton-trainingszeiten"),
    ("Badminton", "Kontakt", "badminton-sg-reutlingen/kontakt-badminton"),
    ("Fussball", "Abteilungsleitung", "fussball/abteilungsleitung"),
    ("Fussball", "Aktive - Trainingszeiten", "fussball/fussball-sg-reutlingen-aktive-mannschaft/trainingszeiten"),
    ("Fussball", "AH - Trainingszeiten", "fussball/ah-fussball/fussball-ah-training"),
    ("Fussball", "Jugend - Trainingszeiten", "fussball/sg-reutlingen-fussball-jugend/fussball-jugend-trainingszeiten"),
    ("Fussball", "Jugend - Trainer", "fussball/sg-reutlingen-fussball-jugend/jugendleitung-kontakt"),
    ("Fussball", "Kontakt", "fussball/fussball-kontakt"),
    ("Gorodki", "Wir ueber uns", "gorodki-sg-reutlingen/gorodki-wir-ueber-uns"),
    ("Gorodki", "Trainingszeiten", "gorodki-sg-reutlingen/gorodki-wir-ueber-uns/gorodki-trainingszeiten"),
    ("Gorodki", "Kontakt", "gorodki-sg-reutlingen/kontakt-gorodki"),
    ("Jedermann", "Wir ueber uns", "jedermann-sport-sg-reutlingen/jedermann-sport-wir-ueber-uns"),
    ("Jedermann", "Kontakt", "jedermann-sport-sg-reutlingen/jedermann-kontakt"),
    ("Tennis", "Wir ueber uns", "tennis-sg-reutlingen/tennis-wir-ueber-uns"),
    ("Tennis", "Trainingszeiten", "tennis-sg-reutlingen/tennis-wir-ueber-uns/trainingszeiten"),
    ("Tennis", "Clubheimordnung", "tennis-sg-reutlingen/tennis-wir-ueber-uns/clubheimordnung"),
    ("Tennis", "Vermietung Clubheim", "tennis-sg-reutlingen/tennis-wir-ueber-uns/vermietung-clubheim"),
    ("Tennis", "Kontakt", "tennis-sg-reutlingen/kontakt-tennis"),
    ("Volleyball", "Aktuelles", "volleyball-sg-reutlingen/volleyball-aktuelles"),
    ("Volleyball", "Kontakt", "volleyball-sg-reutlingen/volleyball-kontakt"),
]

def fetch_curl(url):
    try:
        result = subprocess.run(
            ["curl", "-s", "-L", "--max-time", "30",
             "-H", "User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
             url],
            capture_output=True, text=True, timeout=35
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout
        return f"ERROR: curl returned {result.returncode}: {result.stderr[:200]}"
    except Exception as e:
        return f"ERROR: {e}"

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

output = []
current_dept = None
total = len(PAGES)

for i, (dept, title, path) in enumerate(PAGES):
    if dept != current_dept:
        output.append(f"\n# {dept}\n")
        current_dept = dept

    url = BASE + path
    sys.stderr.write(f"[{i+1}/{total}] Fetching {dept} - {title}...\n")
    sys.stderr.flush()

    html = fetch_curl(url)
    if html.startswith("ERROR:"):
        output.append(f"\n## {title}\n\n{html}\n")
    else:
        text = extract_content(html)
        output.append(f"\n## {title}\n\n{text}\n")

    time.sleep(2)

result = "\n".join(output)
with open("/home/hschrinn/work/SG-website/scraped-content/departments-content.md", "w") as f:
    f.write(result)

print(f"Done! Scraped {total} pages.")
