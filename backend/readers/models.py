from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from library.models import Book, Chapter, validate_nonempty


class BookComment(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    reader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Читатель")
    text = models.TextField("Комментарий", max_length=2000, validators=[validate_nonempty])
    created_at = models.DateTimeField("Опубликован", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"

    def __str__(self):
        return self.text[:80]


class BookLike(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    reader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Читатель")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["book", "reader"], name="one_like_per_reader_book")]
        verbose_name = "Лайк книги"
        verbose_name_plural = "Лайки книг"

    def __str__(self):
        return f"{self.reader} — {self.book}"


class ReadingProgress(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    reader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Читатель")
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, verbose_name="Последняя открытая глава")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["reader", "book"], name="one_progress_per_reader_book")]
        verbose_name = "Место чтения"
        verbose_name_plural = "Места чтения"

    def clean(self):
        if self.chapter_id and self.book_id and not Chapter.objects.filter(pk=self.chapter_id, book_id=self.book_id).exists():
            raise ValidationError({"chapter": "Выберите главу этой книги."})

    def __str__(self):
        return f"{self.reader} — {self.chapter}"
