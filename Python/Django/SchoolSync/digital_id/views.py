from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, render
from django.views import View
from accounts.models import Role, User
from utils.qr import generate_qr_base64


class DigitalIDCardView(LoginRequiredMixin, View):
    template_name = "digital_id/card.html"

    def get(self, request, user_id=None):
        target = request.user
        if user_id and request.user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.TEACHER)):
            target = get_object_or_404(User, pk=user_id)

        code = target.email
        role_label = target.primary_role or "USER"
        extra = {}
        if hasattr(target, "student_profile"):
            s = target.student_profile
            code = s.student_id
            role_label = "STUDENT"
            extra = {
                "Class": s.school_class.name if s.school_class else "-",
                "Section": s.section.name if s.section else "-",
                "Admission No": s.admission_number,
                "Emergency": s.emergency_contact_phone or "-",
            }
        elif hasattr(target, "teacher_profile"):
            t = target.teacher_profile
            code = t.teacher_id
            role_label = "TEACHER"
            extra = {"Specialization": t.specialization or "-", "Qualification": t.qualification or "-"}
        elif hasattr(target, "staff_profile"):
            st = target.staff_profile
            code = st.staff_id
            role_label = "STAFF"
            extra = {"Department": st.department, "Designation": st.designation or "-"}
        elif hasattr(target, "parent_profile"):
            p = target.parent_profile
            code = p.parent_id
            role_label = "PARENT"
            extra = {"Occupation": p.occupation or "-"}

        qr_uri = generate_qr_base64(f"SCHOOLSYNC|{role_label}|{code}|{target.email}")
        return render(
            request,
            self.template_name,
            {"target_user": target, "id_code": code, "role_label": role_label, "extra": extra, "qr_uri": qr_uri},
        )
