from django.urls import path

from .views import ChatHistoryView, ChatView, LoginView, SignupView

urlpatterns = [
    path('signup', SignupView.as_view(), name='signup'),
    path('login', LoginView.as_view(), name='login'),
    path('chat-history', ChatHistoryView.as_view(), name='chat-history'),
    path('chat', ChatView.as_view(), name='chat'),
]
