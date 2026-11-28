"""Views for dashboard, task CRUD, filtering, and category management."""

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CategoryForm, TaskForm
from .models import Category, Task


SORT_OPTIONS = {
    'due_date_asc': ('Due Date (Earliest)', [F('due_date').asc(nulls_last=True), F('due_time').asc(nulls_last=True), '-created_at']),
    'due_date_desc': ('Due Date (Latest)', [F('due_date').desc(nulls_last=True), F('due_time').desc(nulls_last=True), '-created_at']),
    'created_desc': ('Newest Created', ['-created_at']),
    'created_asc': ('Oldest Created', ['created_at']),
}

SCOPE_META = {
    'all': {
        'title': 'All Tasks',
        'subtitle': 'Organize, filter, and track every task in your workspace.',
        'active_nav': 'all_tasks',
    },
    'today': {
        'title': 'My Day',
        'subtitle': 'Focus on everything scheduled for today.',
        'active_nav': 'my_day',
    },
    'upcoming': {
        'title': 'Upcoming Tasks',
        'subtitle': 'Plan ahead with tasks scheduled for future dates.',
        'active_nav': 'upcoming',
    },
    'completed': {
        'title': 'Completed Tasks',
        'subtitle': 'Review everything you have finished.',
        'active_nav': 'completed',
    },
}


def _safe_redirect(request, fallback='tasks:task_list'):
    """Redirect to a validated next/referer URL or fall back safely."""
    candidate = request.POST.get('next') or request.GET.get('next') or ''
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}
    ):
        return redirect(candidate)
    return redirect(fallback)


def _wants_json(request) -> bool:
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def _compute_user_stats(user) -> dict:
    """Compute dashboard summary statistics and completion percentage."""
    qs = Task.objects.for_user(user)
    total = qs.count()
    pending = qs.filter(status=Task.STATUS_PENDING).count()
    in_progress = qs.filter(status=Task.STATUS_IN_PROGRESS).count()
    completed = qs.filter(status=Task.STATUS_COMPLETED).count()
    overdue = qs.overdue().count()
    today_count = qs.due_today().count()
    completion_rate = round((completed / total) * 100) if total else 0
    return {
        'total_tasks': total,
        'pending_tasks': pending,
        'in_progress_tasks': in_progress,
        'completed_tasks': completed,
        'overdue_tasks': overdue,
        'today_tasks': today_count,
        'completion_rate': completion_rate,
    }


@login_required
def dashboard_view(request):
    """Render the SaaS overview dashboard with summary cards and task sections."""
    base_qs = Task.objects.for_user(request.user).select_related('category')
    stats = _compute_user_stats(request.user)

    now = timezone.localtime()
    hour = now.hour
    if hour < 12:
        greeting = 'Good morning'
    elif hour < 17:
        greeting = 'Good afternoon'
    else:
        greeting = 'Good evening'

    overdue_tasks_list = base_qs.overdue().order_by('due_date', 'due_time')[:5]
    today_tasks_list = base_qs.due_today().order_by('status', 'due_time', '-created_at')[:6]
    upcoming_tasks_list = base_qs.upcoming().order_by('due_date', 'due_time')[:6]
    categories = Category.objects.filter(user=request.user).annotate(
        task_count=Count('tasks')
    )

    return render(
        request,
        'tasks/dashboard.html',
        {
            'active_nav': 'dashboard',
            'greeting': greeting,
            'today_date': now.date(),
            'stats': stats,
            'overdue_tasks_list': overdue_tasks_list,
            'today_tasks_list': today_tasks_list,
            'upcoming_tasks_list': upcoming_tasks_list,
            'categories': categories,
        },
    )


@login_required
def task_list_view(request, scope='all'):
    """Render filterable, searchable, sortable, and paginated task lists."""
    scope_info = SCOPE_META.get(scope, SCOPE_META['all'])
    qs = Task.objects.for_user(request.user).select_related('category')

    if scope == 'today':
        qs = qs.due_today()
    elif scope == 'upcoming':
        qs = qs.upcoming()
    elif scope == 'completed':
        qs = qs.completed()

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    category_filter = request.GET.get('category', '').strip()
    overdue_filter = request.GET.get('overdue', '').strip()
    sort_key = request.GET.get('sort', 'due_date_asc').strip()

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    valid_statuses = {choice[0] for choice in Task.STATUS_CHOICES}
    if status_filter in valid_statuses:
        qs = qs.filter(status=status_filter)
    else:
        status_filter = ''

    valid_priorities = {choice[0] for choice in Task.PRIORITY_CHOICES}
    if priority_filter in valid_priorities:
        qs = qs.filter(priority=priority_filter)
    else:
        priority_filter = ''

    if category_filter == 'none':
        qs = qs.filter(category__isnull=True)
    elif category_filter.isdigit():
        qs = qs.filter(category_id=int(category_filter))
    else:
        category_filter = ''

    if overdue_filter == '1':
        qs = qs.overdue()

    if sort_key not in SORT_OPTIONS:
        sort_key = 'due_date_asc'
    qs = qs.order_by(*SORT_OPTIONS[sort_key][1])

    paginator = Paginator(qs, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    query_params = request.GET.copy()
    query_params.pop('page', None)
    querystring = urlencode(query_params)

    user_categories = Category.objects.filter(user=request.user)
    stats = _compute_user_stats(request.user)

    has_active_filters = any(
        [search_query, status_filter, priority_filter, category_filter, overdue_filter]
    )

    return render(
        request,
        'tasks/task_list.html',
        {
            'active_nav': scope_info['active_nav'],
            'page_title': scope_info['title'],
            'page_subtitle': scope_info['subtitle'],
            'scope': scope,
            'page_obj': page_obj,
            'tasks': page_obj.object_list,
            'categories': user_categories,
            'status_choices': Task.STATUS_CHOICES,
            'priority_choices': Task.PRIORITY_CHOICES,
            'sort_options': SORT_OPTIONS,
            'search_query': search_query,
            'status_filter': status_filter,
            'priority_filter': priority_filter,
            'category_filter': category_filter,
            'overdue_filter': overdue_filter,
            'sort_key': sort_key,
            'querystring': querystring,
            'has_active_filters': has_active_filters,
            'stats': stats,
        },
    )


@login_required
def task_detail_view(request, pk):
    """Display full details for a single user-owned task."""
    task = get_object_or_404(
        Task.objects.select_related('category'),
        pk=pk,
        user=request.user,
    )
    return render(
        request,
        'tasks/task_detail.html',
        {
            'task': task,
            'priority_choices': Task.PRIORITY_CHOICES,
            'active_nav': 'all_tasks',
        },
    )


@login_required
def task_create_view(request):
    """Create a new task owned by the current user."""
    initial = {}
    if request.GET.get('due_date') == 'today':
        initial['due_date'] = timezone.localdate()
    category_id = request.GET.get('category', '')
    if category_id.isdigit():
        if Category.objects.filter(pk=int(category_id), user=request.user).exists():
            initial['category'] = int(category_id)

    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.full_clean()
            task.save()
            messages.success(request, f'Task "{task.title}" created successfully.')
            return redirect('tasks:task_list')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = TaskForm(user=request.user, initial=initial)

    return render(
        request,
        'tasks/task_form.html',
        {
            'form': form,
            'is_edit': False,
            'active_nav': 'all_tasks',
        },
    )


@login_required
def task_update_view(request, pk):
    """Edit an existing task owned by the current user."""
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            updated_task = form.save(commit=False)
            updated_task.full_clean()
            updated_task.save()
            messages.success(
                request,
                f'Task "{updated_task.title}" updated successfully.',
            )
            return redirect('tasks:task_detail', pk=updated_task.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = TaskForm(instance=task, user=request.user)

    return render(
        request,
        'tasks/task_form.html',
        {
            'form': form,
            'task': task,
            'is_edit': True,
            'active_nav': 'all_tasks',
        },
    )


@login_required
def task_delete_view(request, pk):
    """Delete a user-owned task after confirmation."""
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f'Task "{title}" was deleted.')
        return _safe_redirect(request, 'tasks:task_list')

    return render(
        request,
        'tasks/task_confirm_delete.html',
        {
            'task': task,
            'active_nav': 'all_tasks',
        },
    )


@login_required
@require_POST
def task_toggle_complete_view(request, pk):
    """Toggle a task between completed and pending."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status == Task.STATUS_COMPLETED:
        task.status = Task.STATUS_PENDING
        msg = f'Task "{task.title}" marked as pending.'
    else:
        task.status = Task.STATUS_COMPLETED
        msg = f'Task "{task.title}" completed!'
    task.save(update_fields=['status', 'updated_at'])

    if _wants_json(request):
        stats = _compute_user_stats(request.user)
        return JsonResponse(
            {
                'ok': True,
                'message': msg,
                'status': task.status,
                'status_display': task.get_status_display(),
                'is_completed': task.status == Task.STATUS_COMPLETED,
                'is_overdue': task.is_overdue,
                'stats': stats,
            }
        )

    messages.success(request, msg)
    return _safe_redirect(request, 'tasks:task_list')


@login_required
@require_POST
def task_change_priority_view(request, pk):
    """Update a task's priority quickly via inline control or form POST."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    new_priority = request.POST.get('priority', '').strip()
    valid_priorities = {choice[0] for choice in Task.PRIORITY_CHOICES}

    if new_priority not in valid_priorities:
        if _wants_json(request):
            return JsonResponse(
                {'ok': False, 'error': 'Invalid priority selected.'},
                status=400,
            )
        messages.error(request, 'Invalid priority selected.')
        return _safe_redirect(request, 'tasks:task_list')

    task.priority = new_priority
    task.save(update_fields=['priority', 'updated_at'])
    msg = f'Priority for "{task.title}" updated to {task.get_priority_display()}.'

    if _wants_json(request):
        return JsonResponse(
            {
                'ok': True,
                'message': msg,
                'priority': task.priority,
                'priority_display': task.get_priority_display(),
            }
        )

    messages.success(request, msg)
    return _safe_redirect(request, 'tasks:task_list')


@login_required
def category_list_view(request):
    """Display all user categories and handle quick category creation."""
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.full_clean()
            category.save()
            messages.success(
                request,
                f'Category "{category.name}" created successfully.',
            )
            return redirect('tasks:category_list')
        messages.error(request, 'Please correct the category error below.')
    else:
        form = CategoryForm(user=request.user)

    categories = Category.objects.filter(user=request.user).annotate(
        task_count=Count('tasks'),
        completed_count=Count(
            'tasks', filter=Q(tasks__status=Task.STATUS_COMPLETED)
        ),
    )

    return render(
        request,
        'tasks/category_list.html',
        {
            'categories': categories,
            'form': form,
            'color_presets': CategoryForm.COLOR_PRESETS,
            'active_nav': 'categories',
        },
    )


@login_required
def category_update_view(request, pk):
    """Edit an existing user-owned category."""
    category = get_object_or_404(Category, pk=pk, user=request.user)

    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.full_clean()
            updated.save()
            messages.success(
                request,
                f'Category "{updated.name}" updated successfully.',
            )
            return redirect('tasks:category_list')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm(instance=category, user=request.user)

    return render(
        request,
        'tasks/category_form.html',
        {
            'form': form,
            'category': category,
            'color_presets': CategoryForm.COLOR_PRESETS,
            'active_nav': 'categories',
        },
    )


@login_required
def category_delete_view(request, pk):
    """Delete a user-owned category after confirmation."""
    category = get_object_or_404(Category, pk=pk, user=request.user)

    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(
            request,
            f'Category "{name}" deleted. Existing tasks were kept uncategorized.',
        )
        return redirect('tasks:category_list')

    return render(
        request,
        'tasks/category_confirm_delete.html',
        {
            'category': category,
            'active_nav': 'categories',
        },
    )
