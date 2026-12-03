from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from library.models import Book


def epub(last_chapter="<p>Конец.</p>", toc=""):
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>')
        archive.writestr("OPS/book.opf", """
            <package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/">
              <metadata><dc:title>Книга</dc:title><dc:creator>Другой автор</dc:creator></metadata>
              <manifest><item id="b" href="2.xhtml" media-type="application/xhtml+xml"/>
                <item id="a" href="One%201.xhtml" media-type="application/xhtml+xml"/>
                <item id="nav" href="toc.xhtml" media-type="application/xhtml+xml" properties="nav"/></manifest>
              <spine><itemref idref="nav"/><itemref idref="a"/><itemref idref="b"/></spine>
            </package>""")
        archive.writestr("OPS/One 1.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Начало</h1><p>Раз <em>и два</em>.</p><p>Три.</p></body></html>')
        archive.writestr("OPS/2.xhtml", f"<html><body>{last_chapter}</body></html>")
        archive.writestr("OPS/toc.xhtml", f'<html xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="toc">{toc}</nav></body></html>')
    return SimpleUploadedFile("book.epub", buffer.getvalue(), content_type="application/epub+zip")


class EpubImportTests(TestCase):
    url = "/api/v1/books/import/"

    def test_only_signed_in_uploader_owns_imported_chapters_in_spine_order(self):
        self.assertEqual(self.client.post(self.url, {"file": epub()}).status_code, 403)
        user = get_user_model().objects.create_user(username="writer")
        self.client.force_login(user)
        response = self.client.post(self.url, {"file": epub()})
        self.assertEqual(response.status_code, 201, response.content)
        book = Book.objects.get(pk=response.json()["id"], author=user, title="Книга")
        self.assertEqual(list(book.chapters.values_list("number", "title", "text")), [
            (1, "Начало", "Раз и два.\n\nТри."), (2, "Глава 2", "Конец."),
        ])

    def test_invalid_archive_or_final_chapter_creates_no_book(self):
        self.client.force_login(get_user_model().objects.create_user(username="writer"))
        for upload in [SimpleUploadedFile("bad.epub", b"bad"), epub("<p>"), epub("x" * 100001)]:
            with self.subTest(size=upload.size):
                response = self.client.post(self.url, {"file": upload})
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn("detail", response.json())
                self.assertFalse(Book.objects.exists())

    def test_toc_splits_large_document_before_applying_chapter_limit(self):
        self.client.force_login(get_user_model().objects.create_user(username="writer"))
        first, second = "а" * 60000, "б" * 55000
        upload = epub(
            f'<p>Предисловие.</p><div id="one"/><h2>Первая</h2><p>{first}</p>'
            f'<section><h2><a id="two"/>Вторая</h2><p>{second}</p></section>',
            '<a href="2.xhtml#one">Первая</a><a href="2.xhtml#two">Вторая</a>',
        )
        response = self.client.post(self.url, {"file": upload})
        self.assertEqual(response.status_code, 201, response.content)
        chapters = Book.objects.get().chapters.values_list("number", "title", "text")
        self.assertEqual(list(chapters)[1:], [
            (2, "Первая", "Предисловие.\n\n" + first), (3, "Вторая", second),
        ])
