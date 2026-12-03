from django.urls import path

from . import views

urlpatterns = [
    path("books/<int:book_id>/comments/", views.CommentListView.as_view(), name="book-comments"),
    path("comments/<int:comment_id>/", views.CommentDetailView.as_view(), name="comment-detail"),
    path("books/<int:book_id>/like/", views.BookLikeView.as_view(), name="book-like"),
    path("books/<int:book_id>/progress/", views.ReadingProgressView.as_view(), name="reading-progress"),
]
