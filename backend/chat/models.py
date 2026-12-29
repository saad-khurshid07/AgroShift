import uuid

from django.db import models

from farms.models import Field


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    variant = models.CharField(max_length=20)
    created = models.DateTimeField(auto_now_add=True)


class Message(models.Model):
    """One immutable question and checked reply, saved before delivery."""
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    request_id = models.UUIDField()
    question = models.TextField()
    language = models.CharField(max_length=3)
    answer = models.TextField()
    citations = models.JSONField(default=list)
    status = models.CharField(max_length=20)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["conversation", "request_id"], name="unique_chat_turn")]
