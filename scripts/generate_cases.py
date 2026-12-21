import json
import re
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent

cases = json.loads(
    (ROOT / "data/cases.json").read_text(encoding="utf-8")
)

case = next(
    c for c in cases
    if c["id"] == "yamato-h-kinmokusei"
)

def e(value):
    return escape(str(value), quote=True)

def paragraphs(values, css=""):
    attr = f' class="{css}"' if css else ""
    return "\n".join(
        f"<p{attr}>{e(value)}</p>"
        for value in values
    )

def photos(case, home=False):
    items = []
    for photo in case["photos"]:
        img = (
            f'<img src="{e(photo["src"])}" '
            f'alt="{e(photo["alt"])}" loading="lazy">'
        )
        label = e(photo["label"])

        if home:
            items.append(
                f'<div class="photo">'
                f'<span>{label}</span>{img}</div>'
            )
        else:
            items.append(
                f'<figure><figcaption>{label}</figcaption>'
                f'{img}</figure>'
            )

    return (
        '<div class="photos">\n'
        + "\n".join(items)
        + "\n</div>"
    )

def replace_once(text, pattern, replacement):
    result, count = re.subn(
        pattern,
        lambda match: replacement,
        text,
        flags=re.S
    )
    if count != 1:
        raise ValueError(
            f"Expected one match, found {count}: {pattern}"
        )
    return result

title = e(case["title"])
city = e(case["city"])
location = e(case["location"])
species = e("・".join(case["species"]))
url = e(case["detail_url"])

# Main page

home = f"""
<article class="case" id="works-kinmokusei"
 style="scroll-margin-top:140px;">
<h3 class="case-title">{city}｜{title}</h3>
<p class="case-detail">{location}</p>
<p class="case-detail">{species}</p>
{paragraphs([case["request"]] + case["description"] + case["maintenance"], "case-detail")}
{photos(case, home=True)}
<p style="text-align:center;margin:24px 0;">
<a href="/{url}" class="contact-link">
{species}の剪定事例を詳しく見る
</a>
</p>
</article>
"""

# Regional page

regional = f"""
<section class="case">
<h3>{title}</h3>
<p class="location">{location}</p>
{photos(case)}
<p>{e(case["summary"])}</p>
<a href="{url}">詳しい施工事例を見る →</a>
</section>
"""

# Species page

detail = f"""
<p class="location">{location}</p>

<section>
<h2>施工前・施工後</h2>
{photos(case)}
</section>

<section>
<h2>お客様のご要望</h2>
{paragraphs([case["request"]])}
</section>

<section>
<h2>施工内容</h2>
{paragraphs(case["description"])}
</section>

<section>
<h2>今後の管理方針</h2>
{paragraphs(case["maintenance"])}
</section>

"""

updates = {}

path = ROOT / "index.html"
updates[path] = replace_once(
    path.read_text(encoding="utf-8"),
    r'<article\b[^>]*id="works-kinmokusei"[^>]*>.*?</article>',
    home.strip()
)

path = ROOT / "yamato.html"
updates[path] = replace_once(
    path.read_text(encoding="utf-8"),
    r'<section class="case">\s*<h3>キンモクセイの剪定</h3>.*?</section>',
    regional.strip()
)

path = ROOT / "kinmokusei.html"
updates[path] = replace_once(
    path.read_text(encoding="utf-8"),
    r'<p class="location">.*?</section>(?=\s*<section>\s*<h2>キンモクセイの剪定時期について</h2>)',
    detail.strip()
)

# Write only after all checks succeed.

for path, content in updates.items():
    path.write_text(content, encoding="utf-8")
    print(f"Updated: {path.name}")

print("Generation completed successfully.")
