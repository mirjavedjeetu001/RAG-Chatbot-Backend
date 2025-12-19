from django.conf import settings
from django.db import models


class Document(models.Model):
	title = models.CharField(max_length=255)
	content = models.TextField()
	embedding = models.JSONField(default=list, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self) -> str:
		return self.title


class ChatSession(models.Model):
	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_sessions')
	created_at = models.DateTimeField(auto_now_add=True)
	title = models.CharField(max_length=255, blank=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self) -> str:
		return f"Session {self.pk} for {self.user}"


class ChatMessage(models.Model):
	SENDER_CHOICES = (
		('user', 'User'),
		('assistant', 'Assistant'),
	)

	session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
	sender = models.CharField(max_length=20, choices=SENDER_CHOICES)
	content = models.TextField()
	retrieved_context = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['created_at']

	def __str__(self) -> str:
		return f"{self.sender} @ {self.created_at}"
