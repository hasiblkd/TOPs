"""Tests for dashboard, task CRUD, filtering, pagination, categories, and isolation."""

from datetime import time, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Task


class TasksAndCategoriesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            first_name='Alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        self.other_user = User.objects.create_user(
            username='bob',
            first_name='Bob',
            email='bob@example.com',
            password='StrongPassword123!',
        )
        self.work_cat = Category.objects.create(
            user=self.user, name='Work', color='#6366F1'
        )
        self.personal_cat = Category.objects.create(
            user=self.user, name='Personal', color='#22C55E'
        )
        self.other_cat = Category.objects.create(
            user=self.other_user, name='Secret', color='#EF4444'
        )
        self.today = timezone.localdate()

    def test_requires_authentication(self):
        res = self.client.get(reverse('tasks:dashboard'))
        self.assertRedirects(
            res, f"{reverse('accounts:login')}?next={reverse('tasks:dashboard')}"
        )

    def test_task_validation_due_time_requires_due_date(self):
        task = Task(
            user=self.user,
            title='Invalid schedule',
            due_time=time(14, 0),
        )
        with self.assertRaises(ValidationError):
            task.full_clean()

    def test_user_isolation_for_tasks_and_categories(self):
        other_task = Task.objects.create(
            user=self.other_user,
            category=self.other_cat,
            title='Private Bob Task',
        )
        self.client.force_login(self.user)

        self.assertEqual(
            self.client.get(reverse('tasks:task_detail', args=[other_task.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('tasks:task_update', args=[other_task.pk]), {'title': 'Hack'}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('tasks:task_delete', args=[other_task.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('tasks:task_toggle', args=[other_task.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse('tasks:task_priority', args=[other_task.pk]),
                {'priority': 'high'},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('tasks:category_delete', args=[self.other_cat.pk])).status_code,
            404,
        )
        self.assertTrue(Task.objects.filter(pk=other_task.pk).exists())
        self.assertTrue(Category.objects.filter(pk=self.other_cat.pk).exists())

    def test_task_crud_toggle_and_priority(self):
        self.client.force_login(self.user)

        create_res = self.client.post(
            reverse('tasks:task_create'),
            {
                'title': 'Finish Django Report',
                'description': 'Write unit tests and deploy',
                'category': self.work_cat.pk,
                'priority': Task.PRIORITY_HIGH,
                'status': Task.STATUS_PENDING,
                'due_date': self.today.isoformat(),
                'due_time': '18:30',
            },
        )
        self.assertRedirects(create_res, reverse('tasks:task_list'))
        task = Task.objects.get(user=self.user, title='Finish Django Report')

        detail_res = self.client.get(reverse('tasks:task_detail', args=[task.pk]))
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, 'Finish Django Report')

        update_res = self.client.post(
            reverse('tasks:task_update', args=[task.pk]),
            {
                'title': 'Finish Django SaaS App',
                'description': 'Updated notes',
                'category': self.personal_cat.pk,
                'priority': Task.PRIORITY_MEDIUM,
                'status': Task.STATUS_IN_PROGRESS,
                'due_date': (self.today + timedelta(days=2)).isoformat(),
                'due_time': '',
            },
        )
        self.assertRedirects(update_res, reverse('tasks:task_detail', args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.title, 'Finish Django SaaS App')
        self.assertEqual(task.status, Task.STATUS_IN_PROGRESS)

        toggle_res = self.client.post(
            reverse('tasks:task_toggle', args=[task.pk]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(toggle_res.status_code, 200)
        self.assertTrue(toggle_res.json()['is_completed'])
        task.refresh_from_db()
        self.assertEqual(task.status, Task.STATUS_COMPLETED)

        prio_res = self.client.post(
            reverse('tasks:task_priority', args=[task.pk]),
            {'priority': Task.PRIORITY_LOW},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(prio_res.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.priority, Task.PRIORITY_LOW)

        delete_res = self.client.post(reverse('tasks:task_delete', args=[task.pk]))
        self.assertRedirects(delete_res, reverse('tasks:task_list'))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_dashboard_stats_and_filters_and_pagination(self):
        self.client.force_login(self.user)

        Task.objects.create(
            user=self.user,
            category=self.work_cat,
            title='Overdue Audit',
            priority=Task.PRIORITY_HIGH,
            status=Task.STATUS_PENDING,
            due_date=self.today - timedelta(days=2),
        )
        Task.objects.create(
            user=self.user,
            category=self.personal_cat,
            title='Today Workout',
            priority=Task.PRIORITY_MEDIUM,
            status=Task.STATUS_PENDING,
            due_date=self.today,
        )
        Task.objects.create(
            user=self.user,
            category=self.work_cat,
            title='Completed Spec',
            priority=Task.PRIORITY_LOW,
            status=Task.STATUS_COMPLETED,
            due_date=self.today + timedelta(days=1),
        )
        for i in range(7):
            Task.objects.create(
                user=self.user,
                title=f'Upcoming Task {i}',
                due_date=self.today + timedelta(days=i + 1),
            )

        dash_res = self.client.get(reverse('tasks:dashboard'))
        self.assertEqual(dash_res.status_code, 200)
        stats = dash_res.context['stats']
        self.assertEqual(stats['total_tasks'], 10)
        self.assertEqual(stats['completed_tasks'], 1)
        self.assertEqual(stats['overdue_tasks'], 1)
        self.assertEqual(stats['today_tasks'], 1)
        self.assertEqual(stats['completion_rate'], 10)

        search_res = self.client.get(
            reverse('tasks:task_list'),
            {'q': 'Workout', 'category': str(self.personal_cat.pk)},
        )
        self.assertContains(search_res, 'Today Workout')
        self.assertNotContains(search_res, 'Overdue Audit')

        page2_res = self.client.get(reverse('tasks:task_list'), {'page': 2})
        self.assertEqual(page2_res.status_code, 200)
        self.assertEqual(len(page2_res.context['tasks']), 2)

        my_day_res = self.client.get(reverse('tasks:my_day'))
        self.assertContains(my_day_res, 'Today Workout')
        self.assertNotContains(my_day_res, 'Overdue Audit')

    def test_category_crud_preserves_tasks_on_delete(self):
        self.client.force_login(self.user)

        res = self.client.post(
            reverse('tasks:category_list'),
            {'name': 'Finance', 'color': '#0EA5E9'},
        )
        self.assertRedirects(res, reverse('tasks:category_list'))
        cat = Category.objects.get(user=self.user, name='Finance')

        task = Task.objects.create(
            user=self.user, category=cat, title='Pay utility bill'
        )

        edit_res = self.client.post(
            reverse('tasks:category_update', args=[cat.pk]),
            {'name': 'Bills', 'color': '#8B5CF6'},
        )
        self.assertRedirects(edit_res, reverse('tasks:category_list'))
        cat.refresh_from_db()
        self.assertEqual(cat.name, 'Bills')

        del_res = self.client.post(reverse('tasks:category_delete', args=[cat.pk]))
        self.assertRedirects(del_res, reverse('tasks:category_list'))
        task.refresh_from_db()
        self.assertIsNone(task.category)

    def test_all_pages_render_200(self):
        # Unauthenticated pages
        for url_name in ('accounts:login', 'accounts:register'):
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 200, msg=url_name)

        # Authenticated pages
        self.client.force_login(self.user)
        task = Task.objects.create(
            user=self.user,
            category=self.work_cat,
            title='Render Check Task',
            due_date=self.today + timedelta(days=1),
        )
        urls = [
            reverse('tasks:dashboard'),
            reverse('tasks:task_list'),
            reverse('tasks:my_day'),
            reverse('tasks:upcoming'),
            reverse('tasks:completed'),
            reverse('tasks:task_create'),
            reverse('tasks:task_detail', args=[task.pk]),
            reverse('tasks:task_update', args=[task.pk]),
            reverse('tasks:task_delete', args=[task.pk]),
            reverse('tasks:category_list'),
            reverse('tasks:category_update', args=[self.work_cat.pk]),
            reverse('tasks:category_delete', args=[self.work_cat.pk]),
            reverse('accounts:settings'),
        ]
        for url in urls:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, msg=url)
