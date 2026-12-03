from rest_framework import serializers

from library.serializers import UserSerializer
from .models import BookComment


class BookCommentSerializer(serializers.ModelSerializer):
    reader = UserSerializer(read_only=True)

    class Meta:
        model = BookComment
        fields = ("id", "reader", "text", "created_at")
        read_only_fields = ("id", "created_at")


class ProgressInputSerializer(serializers.Serializer):
    chapter_id = serializers.IntegerField(min_value=1)
