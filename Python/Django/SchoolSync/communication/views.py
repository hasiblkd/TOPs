from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from accounts.models import Role, User
from .models import ChatConversation, ChatMessage, ChatParticipant, MessageReport


def can_users_chat(user_a: User, user_b: User) -> bool:
    """Backend relationship-based chat permission check."""
    if user_a == user_b:
        return False
    if user_a.has_role(Role.Code.PRINCIPAL) or user_b.has_role(Role.Code.PRINCIPAL):
        return True
    if user_a.has_role(Role.Code.TEACHER) and user_b.has_role(Role.Code.TEACHER):
        return True
    # Student <-> Subject Teacher or Student <-> Parent or Parent <-> Teacher
    if user_a.has_any_role((Role.Code.STUDENT, Role.Code.PARENT, Role.Code.TEACHER, Role.Code.STAFF)) and user_b.has_any_role(
        (Role.Code.STUDENT, Role.Code.PARENT, Role.Code.TEACHER, Role.Code.STAFF)
    ):
        # Prevent unrelated student-to-student direct chats unless in same class or group
        if user_a.has_role(Role.Code.STUDENT) and user_b.has_role(Role.Code.STUDENT):
            sa = getattr(user_a, "student_profile", None)
            sb = getattr(user_b, "student_profile", None)
            return bool(sa and sb and sa.school_class_id and sa.school_class_id == sb.school_class_id)
        return True
    return False


class ChatHomeView(LoginRequiredMixin, View):
    template_name = "communication/chat.html"

    def get(self, request, conversation_id=None):
        conversations = ChatConversation.objects.filter(participants__user=request.user).distinct()
        active_conv = None
        chat_messages = []
        if conversation_id:
            active_conv = get_object_or_404(ChatConversation, pk=conversation_id, participants__user=request.user)
            ChatMessage.objects.filter(conversation=active_conv).exclude(sender=request.user).update(is_read=True)
            q = request.GET.get("q", "").strip()
            msg_qs = active_conv.messages.select_related("sender")
            if q:
                msg_qs = msg_qs.filter(content__icontains=q)
            chat_messages = msg_qs
        users = User.objects.filter(is_active=True).exclude(pk=request.user.pk)[:50]
        return render(
            request,
            self.template_name,
            {
                "conversations": conversations,
                "active_conv": active_conv,
                "chat_messages": chat_messages,
                "users": users,
            },
        )


class StartDirectChatView(LoginRequiredMixin, View):
    def post(self, request):
        target_id = request.POST.get("target_user_id")
        target = get_object_or_404(User, pk=target_id, is_active=True)
        if not can_users_chat(request.user, target):
            raise PermissionDenied("Relationship policy prohibits direct chat between these users.")

        existing = (
            ChatConversation.objects.filter(
                conversation_type=ChatConversation.ConversationType.DIRECT,
                participants__user=request.user,
            )
            .filter(participants__user=target)
            .first()
        )
        if existing:
            return redirect("communication:room", conversation_id=existing.id)

        conv = ChatConversation.objects.create(
            title=f"{request.user.get_full_name() or request.user.email} & {target.get_full_name() or target.email}",
            conversation_type=ChatConversation.ConversationType.DIRECT,
            created_by=request.user,
        )
        ChatParticipant.objects.create(conversation=conv, user=request.user)
        ChatParticipant.objects.create(conversation=conv, user=target)
        return redirect("communication:room", conversation_id=conv.id)


class SendMessageHTTPView(LoginRequiredMixin, View):
    def post(self, request, conversation_id):
        conv = get_object_or_404(ChatConversation, pk=conversation_id, participants__user=request.user)
        content = request.POST.get("content", "").strip()
        attachment = request.FILES.get("attachment")
        if content or attachment:
            ChatMessage.objects.create(
                conversation=conv,
                sender=request.user,
                content=content,
                attachment=attachment,
            )
        return redirect("communication:room", conversation_id=conv.id)


class ReportMessageView(LoginRequiredMixin, View):
    def post(self, request, message_id):
        msg = get_object_or_404(ChatMessage, pk=message_id, conversation__participants__user=request.user)
        msg.is_reported = True
        msg.save(update_fields=["is_reported"])
        MessageReport.objects.create(
            message=msg,
            reported_by=request.user,
            reason=request.POST.get("reason", "Inappropriate message"),
        )
        messages.warning(request, "Message reported to school administration.")
        return redirect("communication:room", conversation_id=msg.conversation_id)
