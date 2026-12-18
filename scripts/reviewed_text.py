"""Reproduce the reviewed editorial text of an individual reading."""

import re

from article_text import excluded, norm
from lxml import html


def heading(el):
    return re.sub(r"^(?:\d+(?:\.\d+)*|[A-Z]\.\d+)\.?\s+", "", norm(el.text_content()))


def blocks(root):
    """Retain the surrounding explanation when a sentence has inline markup."""
    preserve = {"a", "ul", "li", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "code"}
    for part in root.xpath(
        ".//div[./h2 or ./h3 or ./h4]|.//section[./h2 or ./h3 or ./h4]"
    ):
        name = heading(part.xpath("./h2|./h3|./h4")[0])
        if re.match(
            r"^(For Reviewers|See also|R Packages Used|Further reading|Bibliography|References|Session info|Solutions|Reproduce this|Acknowledgments|Suggested citation|Related (?:topics|articles)|Reading list|Packages used|Software requirements)\b",
            name,
            re.IGNORECASE,
        ):
            part.drop_tree()
    for el in root.xpath(".//blockquote"):
        # The lab's own model report is styled as a callout.
        area = el.getparent().get("id", "")
        if area in ("sec-r-refresher", "sec-introduction") and not el.xpath(
            "preceding-sibling::div[./h2]"
        ):
            el.tag = "div"
        if (
            area.startswith("sec-chapters-")
            and "-labs-lab-" in area
            and area.endswith(("-5-concluding-statement", "-5-report"))
        ):
            el.tag = "div"
    # Keep only individually selected instructional notes from the printed
    # examples. Executable text, program output and comment syntax are omitted.
    for el in root.xpath('.//pre//span[@class="co"]'):
        text = norm(el.text_content())
        if not re.match(r"^# [a-zA-Z]", text) or re.search(
            r"<-|::|[{}]|https?://|library\(", text
        ):
            continue
        if any(
            "data-exclude-editorial" in n.attrib
            or "data-generated" in n.attrib
            or "hidden" in n.attrib
            or n.get("aria-hidden") == "true"
            or "inert" in n.attrib
            or "style" in n.attrib
            or (
                n.tag not in ("pre", "code")
                and "sourceCode" not in n.get("class", "").split()
                and excluded(n)
            )
            for n in [el, *el.iterancestors()]
        ):
            continue
        pre = next(el.iterancestors("pre"))
        box = pre.getparent()
        if "sourceCode" in box.get("class", "").split():
            pre = box
        note = html.Element("p", attrib={"data-example-instruction": ""})
        note.text = text[2:]
        pre.addprevious(note)
    for el in list(root.iterdescendants()):
        if not isinstance(el.tag, str) or el.getparent() is None:
            continue
        if el.tag in preserve:
            original = el.tag
            el.tag = "span"
            skip = bool(excluded(el))
            el.tag = original
        else:
            skip = bool(excluded(el))
        if el.tag == "a" and (
            el.get("href", "").startswith(("references.html#ref-", "#ref-"))
            or "anchor" in el.get("class", "")
        ):
            skip = True
        if el.tag == "code" and not re.fullmatch(
            r"[A-Za-z][\w.:-]{1,39}(?:\(\))?", el.text_content()
        ):
            skip = True
        if "header-section-number" in el.get("class", "").split():
            skip = True
        if skip:
            el.tail = " " + (el.tail or "")
            el.drop_tree()
    for el in root.xpath(".//p|.//li[not(./p)]|.//h1|.//h2|.//h3|.//h4|.//h5"):
        kind = "p"
        if el.tag == "li" or any(n.tag == "li" for n in el.iterancestors()):
            kind = "li"
        if el.tag.startswith("h"):
            kind = "heading"
        value = (
            "".join(el.itertext())
            if el.tag != "li"
            else (el.text or "")
            + "".join(
                ("".join(x.itertext()) if x.tag not in ("ul", "ol", "p", "div") else "")
                + (x.tail or "")
                for x in el
            )
        )
        value = norm(
            re.sub(
                r"https?://\S+|\$[^$\n]+\$|\\\(.*?\\\)|\\\[.*?\\\]",
                " ",
                value,
                flags=re.DOTALL,
            )
        )
        if kind == "heading":
            value = re.sub(r"^(?:\d+(?:\.\d+)*|[A-Z]\.\d+)\.?\s+", "", value)
            if len(value) > 3 and any(c.isalpha() for c in value):
                yield kind, value
            continue
        if (
            len(value) < 8
            or len(re.findall(r"[^\W\d_]{2,}", value)) < 2
            or sum(c.isalpha() for c in value) < len(value) * 0.44
        ):
            continue
        if re.search(
            r"^(?:after completing this chapter|when interpreting|this chapter|this exercise|at the end of this chapter|by the end of|use the shared reviewer|method-specific reviewer|see chapter|see section|resources?[: ]|R\. Heller ·|DOI\b)|isbn|doi\.org",
            value,
            re.IGNORECASE,
        ):
            continue
        if "data-example-instruction" in el.attrib:
            kind = "instruction"
        yield kind, value


def article_blocks(raw):
    doc = html.fromstring(
        raw,
        parser=html.HTMLParser(encoding="UTF-8", no_network=True, remove_comments=True),
    )
    roots = doc.xpath("//*[@data-editorial-body]") or doc.xpath(
        '//main/div[contains(concat(" ",@class," ")," level1 ")]'
    )
    if len(roots) != 1 or any(
        excluded(x) for x in [roots[0], *roots[0].iterancestors()]
    ):
        raise ValueError("Editorial scope changed")
    if roots[0].get("data-editorial-body") is not None:
        headings = doc.xpath("//main//h1")
        if len(headings) == 1:
            title = headings[0]
            if " — " in title.text_content() and roots[0].xpath("./div[./h2]"):
                left, right = title.text_content().split(" — ", 1)
                if right == heading(roots[0].xpath("./div/h2")[0]):
                    title.text = left
            roots[0].insert(0, title)
    return list(blocks(roots[0]))


def checked_text(raw, indices):
    """Match the exact ordered selection before the final fingerprint check."""
    items = article_blocks(raw)
    if (
        not indices
        or any(type(i) is not int or i < 0 or i >= len(items) for i in indices)
        or sorted(set(indices)) != indices
    ):
        raise ValueError("Review the article selection")
    chosen = [items[i][1] for i in indices]
    if len(set(chosen)) != len(chosen):
        raise ValueError("Repeated text in article selection")
    return " ".join(chosen)
