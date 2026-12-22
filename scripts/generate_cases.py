import json
import re
from pathlib import Path
from html import escape
from collections import defaultdict
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://yuukien.github.io/"

cases = json.loads(
    (ROOT / "data/cases.json").read_text(encoding="utf-8")
)

template = (
    ROOT / "templates/species.html"
).read_text(encoding="utf-8")

updates = {}


def e(value):
    return escape(str(value), quote=True)


def read(name):
    path = ROOT / name
    if path in updates:
        return updates[path]
    return path.read_text(encoding="utf-8")


def save(name, content):
    updates[ROOT / name] = content


def paragraphs(values, css=""):
    attr = f' class="{css}"' if css else ""
    return "\n".join(
        f"<p{attr}>{e(value)}</p>"
        for value in values if value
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


def replace_block(text, name, content):
    start = f"<!-- AUTO-{name}-START -->"
    end = f"<!-- AUTO-{name}-END -->"

    pattern = (
        re.escape(start)
        + r".*?"
        + re.escape(end)
    )

    return replace_once(
        text,
        pattern,
        start + "\n\n" + content + "\n\n" + end
    )


def home_case(case, anchor=None):
    anchor = anchor or "works-" + case["id"]
    species = e("・".join(case["species"]))

    return f"""
<article class="case" id="{e(anchor)}"
 style="scroll-margin-top:140px;">
<h3 class="case-title">{e(case["city"])}｜{e(case["title"])}</h3>
<p class="case-detail">{e(case["location"])}</p>
<p class="case-detail">{species}</p>
{paragraphs([case["request"]] + case["description"] + case.get("maintenance", []), "case-detail")}
{photos(case, home=True)}
<p style="text-align:center;margin:24px 0;">
<a href="/{e(case["detail_url"])}" class="contact-link">
{species}の施工事例を詳しく見る
</a>
</p>
</article>
""".strip()


def regional_case(case):
    return f"""
<section class="case">
<h3>{e(case["title"])}</h3>
<p class="location">{e(case["location"])}</p>
{photos(case)}
<p>{e(case["summary"])}</p>
<a href="{e(case["detail_url"])}">詳しい施工事例を見る →</a>
</section>
""".strip()


def detail_case(case, heading=True):
    parts = []

    if heading:
        parts.append(
            f'<h2>{e(case["city"])}｜{e(case["title"])}</h2>'
        )

    parts.append(
        f'<p class="location">{e(case["location"])}</p>'
    )

    parts.append(f"""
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
""")

    if case.get("maintenance"):
        parts.append(f"""
<section>
<h2>今後の管理方針</h2>
{paragraphs(case["maintenance"])}
</section>
""")

    return "\n".join(parts)


# データと画像の確認

ids = set()

for case in cases:
    if case["id"] in ids:
        raise ValueError(
            f'Duplicate case ID: {case["id"]}'
        )

    ids.add(case["id"])

    if not re.fullmatch(r"[a-z0-9-]+", case["id"]):
        raise ValueError("Invalid case ID")

    if not re.fullmatch(
        r"[a-z0-9-]+\.html", case["detail_url"]
    ):
        raise ValueError("Invalid detail URL")

    for photo in case["photos"]:
        if not (ROOT / photo["src"]).is_file():
            raise FileNotFoundError(photo["src"])


# 既存のキンモクセイを維持

legacy_id = "yamato-h-kinmokusei"

legacy = next(
    (c for c in cases if c["id"] == legacy_id),
    None
)

if legacy:
    save(
        "index.html",
        replace_once(
            read("index.html"),
            r'<article\b[^>]*id="works-kinmokusei"[^>]*>.*?</article>',
            home_case(legacy, "works-kinmokusei")
        )
    )

    save(
        "yamato.html",
        replace_once(
            read("yamato.html"),
            r'<section class="case">\s*<h3>キンモクセイの剪定</h3>.*?</section>',
            regional_case(legacy)
        )
    )

    save(
        "kinmokusei.html",
        replace_once(
            read("kinmokusei.html"),
            r'<p class="location">.*?</section>(?=\s*<section>\s*<h2>キンモクセイの剪定時期について</h2>)',
            detail_case(legacy, heading=False)
        )
    )


# 新規施工事例

new_cases = [
    c for c in cases
    if c["id"] != legacy_id
]


# トップページ

index = read("index.html")

tsubaki_cases = [
    c for c in new_cases
    if c["species"] == ["ツバキ"]
]

other_cases = [
    c for c in new_cases
    if c["species"] != ["ツバキ"]
]

index = replace_block(
    index,
    "CASES",
    "\n\n".join(home_case(c) for c in other_cases)
)
index = re.sub(
    r'<!-- AUTO-TSUBAKI-START -->.*?<!-- AUTO-TSUBAKI-END -->',
    '',
    index,
    flags=re.S
)
index = replace_once(
    index,
    r'<article\b[^>]*id="works-mixed"[^>]*>.*?</article>',
    re.search(
        r'<article\b[^>]*id="works-mixed"[^>]*>.*?</article>',
        index,
        flags=re.S
    ).group(0)
        + "\n<!-- AUTO-TSUBAKI-START -->\n"
    + "\n\n".join(home_case(c) for c in tsubaki_cases)
    + "\n<!-- AUTO-TSUBAKI-END -->"
)


# 樹種別目次

menu = []

for case in new_cases:
    species = "・".join(case["species"])

    label = species    
    if species == "ツバキ":
        continue

    menu.append(
        f'<a href="#works-{e(case["id"])}">'
        f'{e(label)}</a>'
    )

index = replace_block(
    index,
    "MENU",
    "\n".join(menu)
)

save("index.html", index)


# 地域別ページ

regions = defaultdict(list)

for case in new_cases:
    regions[case["region"]].append(case)

for region, group in regions.items():
    if not re.fullmatch(r"[a-z0-9-]+", region):
        raise ValueError("Invalid region")

    filename = region + ".html"

    save(
        filename,
        replace_block(
            read(filename),
            "CASES",
            "\n\n".join(
                regional_case(c) for c in group
            )
        )
    )


# 樹種別ページ

groups = defaultdict(list)

for case in new_cases:
    groups[case["detail_url"]].append(case)

for filename, group in groups.items():
    first = group[0]

    species = "・".join(first["species"])

    cities = "・".join(
        dict.fromkeys(c["city"] for c in group)
    )

    heading = f"{cities}の{species}の施工事例"

    title = heading + "｜庭師 優樹園"

    description = (
        f"植木屋 優樹園。"
        f"{cities}で行った{species}のお手入れを"
        f"施工前・施工後の写真とともにご紹介します。"
    )

    image = first["photos"][-1]["src"]

    content = "\n\n".join(
        detail_case(c) for c in group
    )

    path = ROOT / filename

    if path.exists():
        existing = read(filename)

        if "<!-- AUTO-DETAIL-START -->" not in existing:
            raise ValueError(
                f"Existing page needs migration: {filename}"
            )

        if "{{CASES}}" not in existing:
            if filename != "kinmokusei.html":
                raise ValueError(
                    f"Review existing page: {filename}"
                )

    values = {
        "TITLE": e(title),
        "DESCRIPTION": e(description),
        "CANONICAL": e(BASE + filename),
        "OG_IMAGE": e(BASE + image),
        "SPECIES": e(species),
        "HEADING": e(heading),
        "CASES": content
    }

    html = re.sub(
        r"\{\{([A-Z_]+)\}\}",
        lambda m: values[m.group(1)],
        template
    )

    save(filename, html)


# サイトマップ

namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"

ET.register_namespace("", namespace)

root = ET.fromstring(read("sitemap.xml"))

known = {
    loc.text
    for loc in root.findall(
        f"{{{namespace}}}url/{{{namespace}}}loc"
    )
}

for case in cases:
    url = BASE + case["detail_url"]

    if url not in known:
        node = ET.SubElement(
            root, f"{{{namespace}}}url"
        )

        ET.SubElement(
            node, f"{{{namespace}}}loc"
        ).text = url

        known.add(url)

ET.indent(root, space="  ")

save(
    "sitemap.xml",
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    + ET.tostring(root, encoding="unicode")
    + "\n"
)


# すべての生成処理が成功してから保存

for path, content in updates.items():
    path.write_text(content, encoding="utf-8")
    print(f"Updated: {path.name}")

print("Generation completed successfully.")
