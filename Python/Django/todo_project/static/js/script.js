/**
 * TaskFlow Frontend Interactions
 * - Mobile sidebar drawer toggle
 * - Delete confirmation modal wiring
 * - AJAX task completion toggle & inline priority update
 * - Category color swatch preset selector
 * - Auto-dismiss flash alerts
 */

document.addEventListener('DOMContentLoaded', () => {
  initSidebarDrawer();
  initDeleteModal();
  initTaskToggleButtons();
  initPrioritySelectors();
  initCategoryColorPresets();
  initAutoDismissAlerts();
});

function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) {
    return parts.pop().split(';').shift();
  }
  return '';
}

function showToastMessage(message, level = 'success') {
  const container = document.getElementById('flash-messages-container');
  if (!container) return;

  const alert = document.createElement('div');
  alert.className = `alert alert-${level} alert-dismissible fade show shadow-sm border-0 rounded-3`;
  alert.setAttribute('role', 'alert');
  alert.innerHTML = `
    <span></span>
    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
  `;
  alert.querySelector('span').textContent = message;
  container.appendChild(alert);

  setTimeout(() => {
    if (window.bootstrap && alert.isConnected) {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }
  }, 4000);
}

function initSidebarDrawer() {
  const sidebar = document.getElementById('appSidebar');
  const backdrop = document.getElementById('sidebarBackdrop');
  const toggleBtn = document.getElementById('sidebarToggleBtn');
  const closeBtn = document.getElementById('sidebarCloseBtn');

  if (!sidebar || !backdrop) return;

  const openDrawer = () => {
    sidebar.classList.add('open');
    backdrop.classList.add('open');
  };

  const closeDrawer = () => {
    sidebar.classList.remove('open');
    backdrop.classList.remove('open');
  };

  if (toggleBtn) toggleBtn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  backdrop.addEventListener('click', closeDrawer);
}

function initDeleteModal() {
  const modalEl = document.getElementById('deleteConfirmModal');
  if (!modalEl) return;

  const form = document.getElementById('deleteConfirmForm');
  const targetNameEl = document.getElementById('deleteTargetName');
  const targetHintEl = document.getElementById('deleteTargetHint');

  document.querySelectorAll('[data-delete-trigger]').forEach((btn) => {
    btn.addEventListener('click', (event) => {
      event.preventDefault();
      const actionUrl = btn.getAttribute('data-delete-url');
      const itemName = btn.getAttribute('data-delete-name') || 'this item';
      const itemHint =
        btn.getAttribute('data-delete-hint') ||
        'This action cannot be undone.';

      if (form && actionUrl) form.setAttribute('action', actionUrl);
      if (targetNameEl) targetNameEl.textContent = itemName;
      if (targetHintEl) targetHintEl.textContent = itemHint;

      if (window.bootstrap) {
        bootstrap.Modal.getOrCreateInstance(modalEl).show();
      }
    });
  });
}

function initTaskToggleButtons() {
  const csrfToken = getCookie('csrftoken');

  document.querySelectorAll('.js-task-toggle-form').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();

      const btn = form.querySelector('.task-toggle-btn');
      const card = form.closest('.task-item');
      const statusBadge = card ? card.querySelector('.js-status-badge') : null;
      const overdueBadge = card ? card.querySelector('.js-overdue-badge') : null;

      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
            Accept: 'application/json',
          },
          body: new FormData(form),
        });

        if (!response.ok) {
          form.submit();
          return;
        }

        const data = await response.json();
        if (!data.ok) return;

        if (btn) {
          btn.classList.toggle('is-completed', data.is_completed);
          btn.setAttribute(
            'aria-label',
            data.is_completed ? 'Mark task as pending' : 'Mark task as completed'
          );
        }

        if (card) {
          card.classList.toggle('task-completed', data.is_completed);
          card.classList.toggle('task-overdue', Boolean(data.is_overdue));
        }

        if (statusBadge) {
          statusBadge.textContent = data.status_display;
          statusBadge.className = `pill-badge js-status-badge badge-status-${data.status}`;
        }

        if (overdueBadge) {
          overdueBadge.classList.toggle('d-none', !data.is_overdue);
        }

        if (data.stats) {
          updateStatElements(data.stats);
        }

        showToastMessage(data.message, 'success');
      } catch (_err) {
        form.submit();
      }
    });
  });
}

function updateStatElements(stats) {
  const mapping = {
    total_tasks: '[data-stat="total_tasks"]',
    pending_tasks: '[data-stat="pending_tasks"]',
    completed_tasks: '[data-stat="completed_tasks"]',
    overdue_tasks: '[data-stat="overdue_tasks"]',
    today_tasks: '[data-stat="today_tasks"]',
  };

  Object.entries(mapping).forEach(([key, selector]) => {
    document.querySelectorAll(selector).forEach((el) => {
      if (typeof stats[key] !== 'undefined') {
        el.textContent = stats[key];
      }
    });
  });

  document.querySelectorAll('[data-stat="completion_rate"]').forEach((el) => {
    el.textContent = `${stats.completion_rate}%`;
  });

  document.querySelectorAll('[data-stat-bar="completion_rate"]').forEach((bar) => {
    bar.style.width = `${stats.completion_rate}%`;
    bar.setAttribute('aria-valuenow', stats.completion_rate);
  });
}

function initPrioritySelectors() {
  const csrfToken = getCookie('csrftoken');

  document.querySelectorAll('.js-priority-select').forEach((select) => {
    select.addEventListener('change', async () => {
      const form = select.closest('form');
      if (!form) return;

      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
            Accept: 'application/json',
          },
          body: new FormData(form),
        });

        if (!response.ok) {
          form.submit();
          return;
        }

        const data = await response.json();
        if (data.ok) {
          showToastMessage(data.message, 'info');
        }
      } catch (_err) {
        form.submit();
      }
    });
  });
}

function initCategoryColorPresets() {
  const colorInput = document.querySelector('input[type="color"][name="color"]');
  if (!colorInput) return;

  document.querySelectorAll('.js-color-swatch').forEach((swatch) => {
    swatch.addEventListener('click', () => {
      const hex = swatch.getAttribute('data-color');
      if (hex) {
        colorInput.value = hex;
      }
    });
  });
}

function initAutoDismissAlerts() {
  document.querySelectorAll('.alert-auto-dismiss').forEach((alert) => {
    setTimeout(() => {
      if (window.bootstrap && alert.isConnected) {
        bootstrap.Alert.getOrCreateInstance(alert).close();
      }
    }, 4500);
  });
}
