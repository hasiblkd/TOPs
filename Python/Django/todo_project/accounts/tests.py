"""Tests for user registration, login, logout, and profile settings."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from tasks.models import Category


class AccountsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            first_name='Alice',
            last_name='Smith',
            email='alice@example.com',
            password='StrongPassword123!',
        )

    def test_register_creates_user_and_seeds_categories(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'bob',
                'first_name': 'Bob',
                'last_name': 'Jones',
                'email': 'bob@example.com',
                'password1': 'AnotherStrongPass99!',
                'password2': 'AnotherStrongPass99!',
            },
        )
        self.assertRedirects(response, reverse('tasks:dashboard'))
        bob = User.objects.get(username='bob')
        self.assertEqual(
            Category.objects.filter(user=bob).count(),
            len(Category.DEFAULT_CATEGORIES),
        )

    def test_register_rejects_weak_password_and_duplicate_email(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'charlie',
                'first_name': 'Charlie',
                'last_name': 'Brown',
                'email': 'alice@example.com',
                'password1': '12345',
                'password2': '12345',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='charlie').exists())
        form = response.context['form']
        self.assertIn('email', form.errors)
        self.assertIn('password2', form.errors)

    def test_login_and_logout_flow(self):
        res = self.client.post(
            reverse('accounts:login'),
            {'username': 'alice', 'password': 'StrongPassword123!'},
        )
        self.assertRedirects(res, reverse('tasks:dashboard'))

        logout_res = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_res, reverse('accounts:login'))

    def test_settings_profile_and_password_update(self):
        self.client.force_login(self.user)

        profile_res = self.client.post(
            reverse('accounts:settings'),
            {
                'action': 'profile',
                'username': 'alice',
                'first_name': 'Alicia',
                'last_name': 'Smith',
                'email': 'alice@example.com',
            },
        )
        self.assertRedirects(profile_res, reverse('accounts:settings'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Alicia')

        pw_res = self.client.post(
            reverse('accounts:settings'),
            {
                'action': 'password',
                'old_password': 'StrongPassword123!',
                'new_password1': 'BrandNewSecurePass88!',
                'new_password2': 'BrandNewSecurePass88!',
            },
        )
        self.assertRedirects(pw_res, reverse('accounts:settings'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNewSecurePass88!'))
