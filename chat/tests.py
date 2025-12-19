from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class AuthAndChatTests(APITestCase):
	def setUp(self):
		self.signup_url = reverse('signup')
		self.login_url = reverse('login')
		self.chat_url = reverse('chat')
		self.history_url = reverse('chat-history')

	def test_signup_and_login(self):
		signup_payload = {'username': 'alice', 'email': 'alice@example.com', 'password': 'complexpass'}
		resp = self.client.post(self.signup_url, signup_payload, format='json')
		self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
		self.assertIn('access', resp.data)

		login_payload = {'email_or_username': 'alice', 'password': 'complexpass'}
		resp = self.client.post(self.login_url, login_payload, format='json')
		self.assertEqual(resp.status_code, status.HTTP_200_OK)
		self.assertIn('access', resp.data)

	def test_chat_flow(self):
		self.client.post(self.signup_url, {'username': 'bob', 'email': 'bob@example.com', 'password': 'complexpass'}, format='json')
		login = self.client.post(self.login_url, {'email_or_username': 'bob', 'password': 'complexpass'}, format='json')
		token = login.data['access']
		self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

		chat_resp = self.client.post(self.chat_url, {'message': 'How do I login?'}, format='json')
		self.assertEqual(chat_resp.status_code, status.HTTP_200_OK)
		self.assertIn('response', chat_resp.data)

		history_resp = self.client.get(self.history_url)
		self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
		self.assertGreaterEqual(len(history_resp.data.get('sessions', [])), 1)

# Create your tests here.
