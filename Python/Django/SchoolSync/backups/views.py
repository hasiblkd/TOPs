from pathlib import Path
from django.contrib import messages
from django.core.management import call_command
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView
from accounts.models import Role
from audit_logs.services import log_action
from utils.rbac import RoleRequiredMixin
from .models import BackupRecord
from .tasks import create_database_backup, send_daily_ai_tip_email


class BackupListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = BackupRecord
    template_name = "backups/list.html"
    context_object_name = "backups"


class BackupCreateView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request):
        record = create_database_backup(trigger_type=BackupRecord.TriggerType.MANUAL, user=request.user)
        log_action("CREATE_BACKUP", "BackupRecord", record.id, new_value={"path": record.file_path})
        messages.success(request, f"Backup created ({record.size_bytes} bytes).")
        return redirect("backups:list")


class BackupDownloadView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def get(self, request, pk):
        record = get_object_or_404(BackupRecord, pk=pk)
        path = Path(record.file_path)
        return FileResponse(open(path, "rb"), as_attachment=True, filename=path.name)


class BackupRestoreView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request, pk):
        record = get_object_or_404(BackupRecord, pk=pk)
        if Path(record.file_path).exists():
            call_command("loaddata", record.file_path)
            log_action("RESTORE_BACKUP", "BackupRecord", record.id)
            messages.success(request, "Database backup restored.")
        else:
            messages.error(request, "Backup file not found on disk.")
        return redirect("backups:list")


class TriggerDailyEmailView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request):
        res = send_daily_ai_tip_email()
        messages.success(request, res)
        return redirect("backups:list")
