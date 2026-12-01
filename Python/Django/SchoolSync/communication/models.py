from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class ChatConversation(TimeStampedModel):
    class ConversationType(models.TextChoices):
        DIRECT = "DIRECT", "One-to-One"
        GROUP = "GROUP", "Group Chat"
        CLASS_GROUP = "CLASS", "Class Group"
        SUBJECT_GROUP = "SUBJECT", "Subject Group"

    title = models.CharField(max_length=150, blank=True)
    conversation_type = models.CharField(
        max_length=15, choices=ConversationType.choices, default=ConversationType.DIRECT
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_chats"
    )

    def __str__(self):
        return self.title or f"Chat #{self.id}"


class ChatParticipant(TimeStampedModel):
    conversation = models.ForeignKey(
        ChatConversation, on_delete=models.CASCADE, related_name="participants"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_participations"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["conversation", "user"], name="uniq_chat_participant")
        ]


class ChatMessage(TimeStampedModel):
    conversation = models.ForeignKey(
        ChatConversation, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    content = models.TextField(blank=True)
    attachment = models.FileField(
        upload_to="chat_files/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_upload_extension],
    )
    is_delivered = models.BooleanField(default=True)
    is_read = models.BooleanField(default=False)
    is_reported = models.BooleanField(default=False)

    class Meta:
        ordering = ("created_at",)


class MessageReport(TimeStampedModel):
    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, related_name="reports")
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField()
    is_resolved = models.BooleanField(default=False)
