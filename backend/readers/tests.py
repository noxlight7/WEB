from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from library.models import Book, Chapter
from .models import BookComment, BookLike, ReadingProgress


class ReadersTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user(username="writer")
        cls.reader = get_user_model().objects.create_user(username="reader")
        cls.book = Book.objects.create(title="Книга", author=cls.author)
        cls.first = Chapter.objects.create(book=cls.book, number=1, title="Начало", text="Текст")
        cls.second = Chapter.objects.create(book=cls.book, number=2, title="Конец", text="Текст")
        cls.comments = reverse("book-comments", args=[cls.book.pk])
        cls.likes = reverse("book-like", args=[cls.book.pk])
        cls.progress = reverse("reading-progress", args=[cls.book.pk])

    def setUp(self):
        self.client = APIClient()

    def test_guest_reads_feedback_but_cannot_write_or_read_private_progress(self):
        self.assertEqual(self.client.get(self.comments).json(), [])
        self.assertEqual(self.client.get(self.likes).json(), {"liked": False, "count": 0})
        self.assertEqual(self.client.post(self.comments, {"text": "X"}, format="json").status_code, 403)
        self.assertEqual(self.client.put(self.likes).status_code, 403)
        self.assertEqual(self.client.delete(self.likes).status_code, 403)
        self.assertEqual(self.client.get(self.progress).status_code, 403)
        self.assertEqual(self.client.put(self.progress, {"chapter_id": self.first.pk}, format="json").status_code, 403)

    def test_comment_author_comes_from_session_and_only_they_can_remove_it(self):
        self.client.force_login(self.reader)
        for text in ("  ", "я" * 2001):
            self.assertEqual(self.client.post(self.comments, {"text": text}, format="json").status_code, 400)
        result = self.client.post(self.comments, {"text": " Хорошая книга ", "reader": self.author.pk}, format="json")
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["reader"]["id"], self.reader.pk)
        self.assertEqual(result.data["text"], "Хорошая книга")
        self.assertEqual(APIClient().get(self.comments).json()[0]["id"], result.data["id"])
        url = reverse("comment-detail", args=[result.data["id"]])
        self.client.force_login(self.author)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(BookComment.objects.exists())

    def test_repeated_likes_and_removals_affect_only_the_current_reader(self):
        self.client.force_login(self.author)
        for _ in range(2):
            self.assertEqual(self.client.put(self.likes).json(), {"liked": True, "count": 1})
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.likes).json(), {"liked": False, "count": 1})
        self.assertEqual(self.client.put(self.likes).json(), {"liked": True, "count": 2})
        for _ in range(2):
            self.assertEqual(self.client.delete(self.likes).json(), {"liked": False, "count": 1})
        self.assertEqual(BookLike.objects.get().reader, self.author)

    def test_progress_is_private_per_book_and_survives_a_new_session(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(self.progress).json(), {"chapter_id": None})
        for chapter in (self.second, self.first):
            self.assertEqual(self.client.put(self.progress, {"chapter_id": chapter.pk}, format="json").status_code, 200)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.progress).json(), {"chapter_id": None})
        self.client.put(self.progress, {"chapter_id": self.second.pk}, format="json")
        other = Book.objects.create(title="Другая книга", author=self.author)
        other_chapter = Chapter.objects.create(book=other, number=1, title="Начало", text="Текст")
        other_url = reverse("reading-progress", args=[other.pk])
        self.assertEqual(self.client.put(other_url, {"chapter_id": other_chapter.pk}, format="json").status_code, 200)
        self.assertEqual(self.client.put(self.progress, {"chapter_id": other_chapter.pk}, format="json").status_code, 404)
        self.assertEqual(self.client.get(self.progress).json(), {"chapter_id": self.second.pk})
        self.assertEqual(ReadingProgress.objects.count(), 3)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(self.progress).json(), {"chapter_id": self.first.pk})
        self.first.delete()
        self.assertEqual(self.client.get(self.progress).json(), {"chapter_id": None})

    def test_reader_activity_is_deleted_with_the_book(self):
        BookLike.objects.create(book=self.book, reader=self.reader)
        BookComment.objects.create(book=self.book, reader=self.reader, text="Текст")
        ReadingProgress.objects.create(book=self.book, reader=self.reader, chapter=self.second)
        self.book.delete()
        self.assertFalse(BookComment.objects.exists())
        self.assertFalse(BookLike.objects.exists())
        self.assertFalse(ReadingProgress.objects.exists())

    def test_session_writes_require_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.reader)
        self.assertEqual(client.put(self.likes).status_code, 403)
        token = client.get(reverse("auth-csrf")).json()["csrfToken"]
        self.assertEqual(client.put(self.likes, HTTP_X_CSRFTOKEN=token).status_code, 200)
