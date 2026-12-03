from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from library.models import Book, Chapter
from .models import BookComment, BookLike, ReadingProgress
from .serializers import BookCommentSerializer, ProgressInputSerializer


class CommentListView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, book_id):
        book = get_object_or_404(Book, pk=book_id)
        comments = BookComment.objects.filter(book=book).select_related("reader")
        return Response(BookCommentSerializer(comments, many=True).data)

    @transaction.atomic
    def post(self, request, book_id):
        book = get_object_or_404(Book.objects.select_for_update(), pk=book_id)
        serializer = BookCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(book=book, reader=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, comment_id):
        comment = get_object_or_404(BookComment, pk=comment_id)
        if comment.reader_id != request.user.pk:
            raise PermissionDenied("Удалить комментарий может только его автор.")
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(never_cache, name="dispatch")
class BookLikeView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, book_id):
        book = get_object_or_404(Book, pk=book_id)
        likes = BookLike.objects.filter(book=book).aggregate(
            count=Count("pk"), mine=Count("pk", filter=Q(reader_id=request.user.pk)),
        )
        return Response({"count": likes["count"], "liked": bool(likes["mine"])})

    @transaction.atomic
    def put(self, request, book_id):
        book = get_object_or_404(Book.objects.select_for_update(), pk=book_id)
        BookLike.objects.get_or_create(book=book, reader=request.user)
        return Response({"count": BookLike.objects.filter(book=book).count(), "liked": True})

    @transaction.atomic
    def delete(self, request, book_id):
        book = get_object_or_404(Book.objects.select_for_update(), pk=book_id)
        likes = BookLike.objects.filter(book=book)
        likes.filter(reader=request.user).delete()
        return Response({"count": likes.count(), "liked": False})


@method_decorator(never_cache, name="dispatch")
class ReadingProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, book_id):
        book = get_object_or_404(Book, pk=book_id)
        chapter_id = ReadingProgress.objects.filter(
            reader=request.user, book=book, chapter__book=book,
        ).values_list("chapter_id", flat=True).first()
        return Response({"chapter_id": chapter_id})

    @transaction.atomic
    def put(self, request, book_id):
        serializer = ProgressInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chapter = get_object_or_404(
            Chapter.objects.select_for_update(), pk=serializer.validated_data["chapter_id"], book_id=book_id,
        )
        ReadingProgress.objects.update_or_create(
            reader=request.user, book_id=book_id, defaults={"chapter": chapter},
        )
        return Response({"chapter_id": chapter.pk})
