from html import unescape
from html.entities import html5
from pathlib import PurePosixPath
from posixpath import dirname, join, normpath
from urllib.parse import unquote
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as CompressionError

from django.utils.html import strip_tags
from lxml import etree
from rest_framework.exceptions import ValidationError


def invalid(message):
    raise ValidationError({"detail": message})


def archive_path(source, href):
    return normpath(join(dirname(source), unquote(href))) if href else source


def toc_sections(manifest, package_path, archive, read_xml):
    sections = {}
    for item in manifest.values():
        if "nav" not in item.get("properties", "").split():
            continue
        path = archive_path(package_path, item.attrib["href"])
        if path not in archive.namelist():
            continue
        for nav in read_xml(path).iter("{*}nav"):
            if "toc" not in nav.get("{http://www.idpf.org/2007/ops}type", "").split():
                continue
            for link in nav.iter("{*}a"):
                href = link.get("href")
                label = " ".join("".join(link.itertext()).split())
                if href and label:
                    file, _, anchor = href.partition("#")
                    sections.setdefault(archive_path(path, file), {}).setdefault(unquote(anchor), label)
    return sections


def chapter_sections(document, labels):
    body = document.find("{*}body")
    if body is None:
        invalid("В EPUB повреждён документ главы.")
    etree.strip_elements(body, "{*}script", "{*}style", "{*}nav", "{*}svg", with_tail=False)
    headings = ("{*}h1", "{*}h2", "{*}h3")
    first_heading = next(body.iter(*headings), None)
    fallback = (document.findtext("{*}head/{*}title") or "").strip()
    starts = {body: labels[""]} if "" in labels else {}
    if labels:
        for node in body.iter():
            label = labels.get(node.get("id") or node.get("name"))
            if label:
                # Ссылка оглавления может вести на якорь внутри заголовка.
                starts[next(node.iterancestors(*headings), node)] = label

    title = None
    at_start = False
    pieces = []
    blocks = {"p", "div", "section", "li", "br", "blockquote", "h1", "h2", "h3", "h4", "tr"}
    walk = etree.iterwalk(body, events=("start", "end"))
    for event, node in walk:
        opening = event == "start"
        if opening and node in starts:
            if title is not None:
                yield title, pieces
                pieces = []
            title = starts[node]
            at_start = True
        tag = etree.QName(node).localname
        if opening and tag in {"h1", "h2", "h3"}:
            heading = " ".join("".join(node.itertext()).split())
            if not starts and node is first_heading:
                fallback = heading or fallback
                walk.skip_subtree()
                continue
            if at_start and heading == title:
                at_start = False
                walk.skip_subtree()
                continue
        if tag in blocks:
            pieces.append("\n")
        part = (node.text if opening else node.tail) or ""
        pieces.append(part.replace("\n", " "))
        if at_start and part.strip():
            at_start = False
    yield title or fallback, pieces


def read_epub(upload):
    if not upload:
        invalid("Выберите файл EPUB.")
    if upload.size > 10 * 1024**2:
        invalid("Максимальный размер EPUB — 10 МБ.")
    chapters = []
    remaining = 16 * 1024**2
    parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_comments=True, remove_pis=True)
    try:
        with ZipFile(upload) as archive:
            def read_xml(path):
                nonlocal remaining
                entry = archive.getinfo(path)
                if entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED) or entry.flag_bits & 1:
                    invalid("Для импорта нужен EPUB без шифрования со стандартным сжатием.")
                if entry.file_size > min(2 * 1024**2, remaining):
                    invalid("Содержимое EPUB слишком велико для импорта.")
                remaining -= entry.file_size
                with archive.open(entry) as source:
                    root = etree.fromstring(source.read(entry.file_size + 1), parser)
                # XHTML 1.1 часто использует &nbsp;. Подставляем только известные символы HTML.
                for entity in list(root.iter(etree.Entity)):
                    span = etree.Element("span")
                    span.text = html5[entity.name + ";"]
                    span.tail = entity.tail
                    entity.getparent().replace(entity, span)
                return root

            container = read_xml("META-INF/container.xml")
            rootfile = container.find("{*}rootfiles/{*}rootfile")
            if rootfile is None:
                invalid("В EPUB отсутствует описание книги.")
            path = rootfile.attrib["full-path"]
            package = read_xml(path)
            title = package.findtext("{*}metadata/{*}title") or PurePosixPath(upload.name).stem
            description = package.findtext("{*}metadata/{*}description") or ""
            manifest = {item.attrib["id"]: item for item in package.iterfind("{*}manifest/{*}item")}
            sections = toc_sections(manifest, path, archive, read_xml)
            for ref in package.iterfind("{*}spine/{*}itemref"):
                item = manifest[ref.attrib["idref"]]
                if ref.get("linear") == "no" or "nav" in item.get("properties", "").split():
                    continue
                if item.get("media-type") != "application/xhtml+xml":
                    continue
                href = archive_path(path, item.attrib["href"].split("#", 1)[0])
                for label, pieces in chapter_sections(read_xml(href), sections.get(href, {})):
                    lines = (" ".join(line.split()) for line in "".join(pieces).splitlines())
                    text = "\n\n".join(filter(None, lines))
                    if not text:
                        continue
                    number = len(chapters) + 1
                    label = label or f"Глава {number}"
                    if len(label) > 160:
                        invalid(f"Название главы {number} содержит {len(label)} знаков. Лимит — 160.")
                    if len(text) > 100000:
                        invalid(f"В главе «{label}» {len(text)} знаков. Лимит — 100 000.")
                    if number > 1000:
                        invalid("Можно импортировать до 1000 глав за раз.")
                    chapters.append({"number": number, "title": label, "text": text})
    except (BadZipFile, KeyError, etree.XMLSyntaxError, EOFError, CompressionError, ValueError, NotImplementedError) as error:
        raise ValidationError({"detail": "Не удалось прочитать EPUB. Проверьте файл и защиту от копирования."}) from error
    if not chapters:
        invalid("В EPUB нет глав с текстом.")
    return {"title": title, "description": unescape(strip_tags(description))}, chapters
