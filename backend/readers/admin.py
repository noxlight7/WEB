from django.contrib import admin

from .models import BookComment, BookLike, ReadingProgress


@admin.register(BookComment)
class BookCommentAdmin(admin.ModelAdmin):
    list_display = ("book", "reader", "text", "created_at")
    search_fields = ("book__title", "reader__username", "text")


@admin.register(BookLike)
class BookLikeAdmin(admin.ModelAdmin):
    list_display = ("book", "reader")
    search_fields = ("book__title", "reader__username")


@admin.register(ReadingProgress)
class ReadingProgressAdmin(admin.ModelAdmin):
    list_display = ("reader", "book", "chapter")
    search_fields = ("book__title", "reader__username")
