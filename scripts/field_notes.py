"""Add cited exercises to the online edition outside the measured passages."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from lxml import etree, html


def add_extension(block, case):
    part = etree.SubElement(block, "section", {"id": "worked-application"})
    etree.SubElement(part, "h3").text = case["title"]
    for paragraph in case["paragraphs"]:
        etree.SubElement(part, "p").text = paragraph
    for ref in case.get("references", []):
        target = urlsplit(ref["url"])
        if target.scheme != "https" or not target.hostname:
            raise ValueError("Check the worked example reference")
        link = etree.SubElement(part, "p")
        etree.SubElement(link, "a", href=ref["url"]).text = ref["title"]


def add_notes(root, readings):
    notes = json.loads(Path(__file__).with_name("field-notes.json").read_text(encoding="utf-8"))
    if not set(notes) <= set(readings):
        raise ValueError("Check article addresses for field notes")
    for path, note in notes.items():
        dest = root / path
        if not dest.resolve().is_relative_to(root.resolve()) or dest.is_symlink():
            raise ValueError("Unexpected destination")
        page = html.fromstring(dest.read_bytes(), parser=html.HTMLParser(encoding="utf-8", no_network=True))
        scopes = page.xpath('//*[@data-editorial-body]') or page.xpath(
            '//main/div[contains(concat(" ",@class," ")," level1 ")]')
        if len(scopes) != 1 or page.xpath('//*[@id="field-note"]'):
            raise ValueError("Check reading structure in " + path)
        body = scopes[0]
        block = html.Element("section", {"id": "field-note", "class": "further-study",
                                         "data-exclude-editorial": "true"})
        etree.SubElement(block, "h2").text = note["heading"]
        for paragraph in note["paragraphs"]:
            etree.SubElement(block, "p").text = paragraph
        source = urlsplit(note["reference"])
        if source.scheme != "https" or not source.hostname:
            raise ValueError("Invalid reference in " + path)
        footer = etree.SubElement(block, "p")
        etree.SubElement(footer, "a", href=note["reference"]).text = note["label"]
        day = 22 if note.get("extension") else 18
        etree.SubElement(footer, "small").text = f" · Online note updated {day} December 2026"
        if note.get("extension"):
            add_extension(block, note["extension"])
        if note.get("abstract"):
            intro = html.Element("p", {"data-exclude-editorial": "true", "class": "chapter-abstract"})
            etree.SubElement(intro, "em").text = note["abstract"]
            body.xpath("./div[./h2]")[0].addprevious(intro)
        before = body.xpath('./section[contains(@class,"further-study")] | '
                            './div[./h2[contains(.,"Further reading") or contains(.,"Exercises") '
                            'or contains(.,"Reproduce the") or contains(.,"Session info")]] | '
                            './nav[contains(@class,"publication-links")]')
        if before:
            before[0].addprevious(block)
        else:
            body.append(block)
        dest.write_bytes(html.tostring(page, method="html", encoding="utf-8", doctype="<!DOCTYPE html>"))
