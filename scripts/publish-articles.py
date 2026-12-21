"""Validate the final reading pages after offline editions are closed."""
from collections import Counter
import base64
import zlib
from reading_pages import make_readings
from field_notes import add_notes
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from lxml import html
from article_text import extract
from reviewed_text import checked_text

ENDPOINT = re.compile(rb'(?:[\w.-]+\.)?met\.vgwort\.de|vgwort[-_]pixel\s*:', re.I)
ADDRESS = re.compile(r'https://vg[a-z0-9]{1,10}\.met\.vgwort\.de/na/[a-f0-9]{32}')
MAIN = re.compile(rb'<main(?=[\s>])[^>]*>',re.I)
BODY = re.compile(rb'<body(?=[\s>])[^>]*>', re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def publish(root, approved, images):
    plan = json.loads((root / 'book-downloads.json').read_text())
    site = approved['site']
    scripts = Path(__file__).parent
    groups = json.loads((scripts/'readings.json').read_text())
    extra = scripts/'study-notes.json'
    supplements = json.loads(extra.read_text()) if extra.exists() else {}
    new = make_readings(root, site, groups, supplements)
    (root/'reading-pages.json').write_text(json.dumps(new, ensure_ascii=False, indent=2))
    pages = [item['path'] for item in plan['chapters'] + new]
    accepted = approved['articles']
    require(plan['site'] == site and set(accepted) <= set(pages)
            and len(set(pages)) == len(pages), 'Book or article inventory changed')
    require(isinstance(images,dict) and set(images) == set(accepted)
            and len(set(images.values())) == len(accepted), 'Incomplete or duplicate article images')
    add_notes(root, approved['readings'])
    data, lines, frequency = {}, {}, Counter()
    for path in pages:
        file = root / path
        require(file.resolve().is_relative_to(root.resolve()) and not file.is_symlink()
                and file.suffix == '.html', 'Invalid chapter path')
        raw = file.read_bytes()
        require(not ENDPOINT.search(raw) and len(MAIN.findall(raw)) == 1, 'Unexpected image or main in '+path)
        document = html.fromstring(raw,parser=html.HTMLParser(encoding='UTF-8',no_network=True))
        blocks = document.find_class('publication-links')
        require(len(blocks) == 1 and set(approved['links']) <= set(blocks[0].xpath('.//a/@href')),
                'Missing publication links in '+path)
        if path == approved['imprint']:
            require(len(document.xpath('//*[@id="vg-wort"]')) == 1 and any(
                'hlpixel-der-vg-wort' in href for href in document.xpath('//main//a/@href')),
                'Missing VG WORT notice')
        title, paragraphs, reason = extract(raw,site+path)
        require(not reason, 'Review chapter structure in '+path)
        data[path], lines[path] = raw, paragraphs
        if path in approved['readings']:
            frequency.update(set(paragraphs))
    require(approved['imprint'] in data and approved['imprint'] not in accepted,
            'Invalid imprint selection')
    updated = {}
    for path, record in accepted.items():
        if 'source_blocks' in record:
            text = checked_text(data[path], record['source_blocks'])
        else:
            text = ' '.join(s for s in lines[path] if frequency[s] < 3)
        require(len(text) == record['characters'] and len(text) > 1800
                and hashlib.sha256(text.encode()).hexdigest() == record['sha256'],
                'Review changed text in '+path)
        image = images[path]
        require(ADDRESS.fullmatch(image) and hashlib.sha256(image.encode()).hexdigest() == record['image_sha256'],
                'Unverified article image for '+path)
        body = BODY.search(data[path])
        require(body and body.end() <= MAIN.search(data[path]).start(), 'Missing opening body in '+path)
        pos = body.end()
        require(re.fullmatch(r'[A-Za-z0-9._/-]+', path), 'Unsafe reading path')
        url = site + path.removesuffix("index.html") if path == "index.html" or path.endswith("/index.html") else site + path
        tag = (
            '<noscript data-reading="' + url + '">'
            '<img src="' + image + '" width="1" height="1" alt="" loading="eager" '
            'fetchpriority="high" style="position:absolute!important;left:-9999px;top:0;width:1px;height:1px" '
            'referrerpolicy="strict-origin-when-cross-origin"></noscript>'
            '<script data-reading-load>(function(){'
            'var n=document.currentScript.previousElementSibling,t=document.createElement("template");'
            't.innerHTML=n.textContent;var img=t.content.querySelector("img");'
            'if(location.href.split("#")[0]===n.dataset.reading){'
            'img.referrerPolicy="no-referrer-when-downgrade";}'
            'n.after(img);})();</script>'
        ).encode()
        raw = data[path][:pos] + tag + data[path][pos:]
        require(len(ENDPOINT.findall(raw)) == 1, 'Unexpected duplicate in '+path)
        doc = html.fromstring(raw, parser=html.HTMLParser(encoding='UTF-8', no_network=True, huge_tree=True))
        require(doc.xpath('//body/*[1][self::noscript and @data-reading]/img/@src') == [image]
                and doc.xpath('//body/noscript/@data-reading') == [url]
                and len(doc.xpath('//body/*[2][self::script and @data-reading-load]')) == 1,
                'Unexpected image placement in '+path)
        updated[path] = raw
    for path, raw in updated.items():
        (root / path).write_bytes(raw)
    print(f'Verified {len(pages)} reading pages and {len(updated)} distinct article images.')


if __name__ == '__main__':
    manifest = json.loads(Path(__file__).with_name('approved-articles.json').read_text())
    publish(Path(sys.argv[1]), manifest, json.loads(zlib.decompress(base64.b64decode(os.environ['ARTICLE_IMAGES']))))
