from typing import Dict

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import ChatMessage, ChatSession
from .rag import generate_ai_response, refresh_index, retrieve
from .serializers import ChatSessionSerializer, LoginSerializer, SignupSerializer
from .tasks import schedule_verification_email

User = get_user_model()


def issue_tokens_for_user(user: User) -> Dict[str, str]:
	refresh = RefreshToken.for_user(user)
	return {'refresh': str(refresh), 'access': str(refresh.access_token)}


class SignupView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		serializer = SignupSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		user = serializer.save()
		schedule_verification_email(user.id, user.email)
		tokens = issue_tokens_for_user(user)
		return Response({'user_id': user.id, **tokens}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		serializer = LoginSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		user = serializer.validated_data['user']
		tokens = issue_tokens_for_user(user)
		return Response(tokens)


class ChatHistoryView(APIView):
	def get(self, request):
		sessions = ChatSession.objects.filter(user=request.user).prefetch_related('messages')
		data = ChatSessionSerializer(sessions, many=True).data
		return Response({'sessions': data})


class ChatView(APIView):
	def post(self, request):
		message = request.data.get('message')
		session_id = request.data.get('session_id')
		if not message:
			return Response({'detail': 'message is required'}, status=status.HTTP_400_BAD_REQUEST)

		with transaction.atomic():
			session = None
			if session_id:
				session = ChatSession.objects.filter(id=session_id, user=request.user).first()
			if session is None:
				session = ChatSession.objects.create(user=request.user, title=message[:100])

			ChatMessage.objects.create(session=session, sender='user', content=message)
			refresh_index()
			docs = retrieve(message)
			assistant_reply, context = generate_ai_response(message, docs)
			ChatMessage.objects.create(
				session=session,
				sender='assistant',
				content=assistant_reply,
				retrieved_context=context,
			)

		return Response({'session_id': session.id, 'response': assistant_reply, 'context': context})
