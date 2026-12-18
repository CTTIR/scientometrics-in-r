"""Publish linked readings in the native book theme and preserve every chapter anchor."""
from copy import deepcopy
from pathlib import Path
import re
from lxml import etree, html


def parse(raw):
    return html.fromstring(raw, parser=html.HTMLParser(encoding='UTF-8', no_network=True))


def output(doc):
    return html.tostring(doc, method='html', encoding='utf-8', doctype='<!DOCTYPE html>')


def words(el):
    return ' '.join(el.text_content().split())


def container(doc):
    main, = doc.xpath('//main')
    sections = main.xpath('./div[contains(concat(" ",@class," ")," level1 ")]')
    return sections[0] if sections else main


def link(href, text):
    item = html.Element('a',href=href)
    item.text = text
    return item


def blocks(doc, subdivisions):
    """Keep the original markup and all local identifiers for each reading."""
    parent = container(doc)
    result = {}
    for part in parent.xpath('./*[./h2 and @id]'):
        key = part.get('id')
        if key not in subdivisions:
            result[key] = part
            continue
        tree = deepcopy(part)
        pieces = tree.xpath('./*[./h3 and @id]')
        if not pieces:
            raise ValueError('Missing subsections in '+key)
        for sub in pieces:
            tree.remove(sub)
        result[key] = tree
        for sub in pieces:
            result[sub.get('id')] = sub
    return result


def metadata(doc, title, url, description):
    book = doc.xpath('string(//title)').split(' | ')[-1]
    if len(book)>75 or ' | ' not in doc.xpath('string(//title)'):
        book = url.split('/')[3].replace('-',' ').title().replace(' In R',' in R')
    name = title+' | '+book
    doc.find('.//title').text = name
    for node in doc.xpath('//head/link[@rel="canonical" or @rel="prev" or @rel="next"]'):
        node.drop_tree()
    head = doc.find('.//head')
    etree.SubElement(head,'link',rel='canonical',href=url)
    for field, value in [('description',description),('og:title',name),('twitter:title',name),
                         ('og:description',description),('twitter:description',description),('og:url',url)]:
        kind = 'property' if field.startswith('og:') else 'name'
        nodes = head.xpath('./meta[@name=$x or @property=$x]',x=field)
        if not nodes:
            nodes = [etree.SubElement(head,'meta',{kind:field})]
        for node in nodes:
            node.set('content',value)


def toc(doc, parent):
    for nav in doc.xpath('//nav[@id="TOC" or @id="toc"]'):
        for old in nav.xpath('./ul'):
            old.drop_tree()
        items = html.Element('ul')
        if nav.get('id')=='toc':
            items.set('class','nav navbar-nav')
        for node in parent.xpath('.//*[./h2 or ./h3]'):
            if not node.get('id'):
                continue
            heading = node.xpath('./h2|./h3')[0]
            a = link('#'+node.get('id'),words(heading))
            a.set('class','nav-link')
            a.set('data-scroll-target',a.get('href'))
            etree.SubElement(items,'li').append(a)
        nav.append(items)


def make_readings(root, site, plan, supplements):
    new = []
    for path, group in plan.items():
        chapter = root / path
        doc = parse(chapter.read_bytes())
        parent = container(doc)
        title = words(doc.xpath('//main//h1')[0])
        parts = blocks(doc, group['subdivide'])
        entries = group['readings']
        keys = [key for entry in entries for key in entry['sections']]
        if len(set(keys))!=len(keys) or set(keys)-parts.keys():
            raise ValueError('Review section boundaries in '+path)
        index = html.Element('details',attrib={'class':'reading-list','data-exclude-editorial':'true'})
        etree.SubElement(index,'summary').text = f'Read as individual articles ({len(entries)})'
        listing = etree.SubElement(index,'ol')
        for entry in entries:
            dest = entry['file']
            etree.SubElement(listing,'li').append(link(dest,entry['title']))
            for key in entry['sections']:
                target = doc.get_element_by_id(key)
                if target.xpath('./h2|./h3'):
                    jump = html.Element('nav',attrib={'aria-label':'Article view'})
                    jump.append(link(dest+'#'+key,'Open as an article'))
                    target.insert(1,jump)
                    break
        panel = doc.xpath('//main//nav[contains(@class,"book-downloads")]')[0]
        panel.addnext(index)
        chapter.write_bytes(output(doc))
        # The chapter also serves as a stable, complete edition. Article views
        # inherit its styles, colour settings, search, sidebar and downloads.
        for n in doc.xpath('//main//nav[@aria-label="Article view"]'):
            n.drop_tree()
        index.drop_tree()
        for node in list(parent):
            if not isinstance(node.tag,str):
                continue
            if node.tag in ('h1','header','nav') or 'page-provenance' in node.get('class',''):
                continue
            parent.remove(node)
        for old in doc.xpath('//nav[@id="toc" or @id="TOC"]/ul'):
            old.drop_tree()
        for i,entry in enumerate(entries):
            dest = chapter.with_name(entry['file'])
            if dest.exists() or dest.suffix!='.html':
                raise ValueError('Overlapping article addresses')
            rel = dest.relative_to(root).as_posix()
            page = deepcopy(doc)
            body = container(page)
            h1 = page.xpath('//main//h1')[0]
            for child in list(h1):
                h1.remove(child)
            h1.text = entry['title']
            route = html.Element('nav',attrib={'aria-label':'Article navigation'})
            route.append(link(chapter.name,title))
            if i:
                route[-1].tail = ' · '
                route.append(link(entries[i-1]['file'],'Previous article'))
            if i+1<len(entries):
                route[-1].tail = ' · '
                route.append(link(entries[i+1]['file'],'Next article'))
            panel = page.xpath('//main//nav[contains(@class,"book-downloads")]')[0]
            panel.addnext(route)
            reading = html.Element('div',attrib={'data-editorial-body':'','class':'article-reading'})
            for key in entry['sections']:
                part = deepcopy(parts[key])
                if part.xpath('./h3'):
                    for h in part.xpath('./h3'):
                        h.tag='h2'
                    part.set('class',part.get('class','').replace('level3','level2'))
                reading.append(part)
            # Retain section numbering and deep links with a single visible title.
            first = reading.xpath('./*/h2')
            if first and words(first[0]) == entry['title']:
                first[0].drop_tree()
            if rel in supplements:
                aside=html.Element('section',attrib={'class':'further-study','data-exclude-editorial':'true'})
                etree.SubElement(aside,'h2').text = supplements[rel]['heading']
                for text in supplements[rel]['paragraphs']:
                    etree.SubElement(aside,'p').text = text
                for target, label in supplements[rel].get('links',[]):
                    line=etree.SubElement(aside,'p')
                    line.append(link(target,label))
                reading.append(aside)
            footer = body.xpath('./nav[contains(@class,"publication-links")]')
            if footer:
                footer[0].addprevious(reading)
            else:
                body.append(reading)
            toc(page,reading)
            ids=set(page.xpath('//@id'))
            for a in page.xpath('//a[starts-with(@href,"#")]'):
                ident=a.get('href')[1:]
                if ident and ident not in ids:
                    a.set('href',chapter.name+'#'+ident)
            description=next((words(p) for p in reading.xpath('.//p') if len(words(p))>70),title)
            metadata(page,entry['title'],site+rel,description[:190])
            dest.write_bytes(output(page))
            new.append({'path':rel,'chapter':path,'title':entry['title']})
    return new
