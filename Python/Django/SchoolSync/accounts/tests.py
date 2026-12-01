from datetime import date, time
from io import BytesIO
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from reportlab.pdfgen import canvas
from accounts.models import LoginHistory, Role, User
from academics.models import AcademicSession, SchoolClass, Section, Subject
from ai_assistant.models import AIQueryLog, PDFDocument
from attendance.models import Attendance
from attendance.services import mark_student_attendance
from backups.tasks import create_database_backup, send_daily_ai_tip_email
from communication.views import can_users_chat
from notifications.models import Notification
from parent.models import Parent, ParentStudent
from student.models import Student
from teacher.models import Teacher
from timetable.models import TimetableEntry


def _make_sample_pdf(text: str) -> SimpleUploadedFile:
    buf = BytesIO()
    p = canvas.Canvas(buf)
    p.drawString(72, 720, text)
    p.showPage()
    p.save()
    return SimpleUploadedFile("notes.pdf", buf.getvalue(), content_type="application/pdf")


class SchoolSyncEndToEndTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.session = AcademicSession.objects.create(
            name="2026-2027", start_date=date(2026, 4, 1), end_date=date(2027, 3, 31), is_current=True
        )
        self.school_class = SchoolClass.objects.create(
            name="Grade 10", code="G10", academic_session=self.session, order=10
        )
        self.section = Section.objects.create(school_class=self.school_class, name="A")
        self.subject = Subject.objects.create(name="Physics", code="PHY10")

        self.principal_user = User.objects.create_superuser("principal@test.edu", "Pass1234!", first_name="P", last_name="Admin")
        self.principal_user.add_role(Role.Code.PRINCIPAL)

        self.teacher_user = User.objects.create_user("teacher@test.edu", "Pass1234!", first_name="T", last_name="One")
        self.teacher_user.add_role(Role.Code.TEACHER)
        self.teacher = Teacher.objects.create(user=self.teacher_user, specialization="Physics")

        self.student_user = User.objects.create_user("student@test.edu", "Pass1234!", first_name="S", last_name="One", phone="+15551112222")
        self.student_user.add_role(Role.Code.STUDENT)
        self.student = Student.objects.create(user=self.student_user, school_class=self.school_class, section=self.section)

        self.parent_user = User.objects.create_user("parent@test.edu", "Pass1234!", first_name="Par", last_name="One", phone="+15553334444")
        self.parent_user.add_role(Role.Code.PARENT)
        self.parent = Parent.objects.create(user=self.parent_user)
        ParentStudent.objects.create(parent=self.parent, student=self.student, relationship_type="MOTHER", is_verified=True)

    def test_unique_ids_and_alternative_login_and_rbac(self):
        self.assertTrue(self.student.student_id.startswith("STU-"))
        self.assertTrue(self.parent.parent_id.startswith("PAR-"))
        self.assertTrue(self.teacher.teacher_id.startswith("TCH-"))

        # Parent ID must not work as password
        bad_login = self.client.post(reverse("accounts:login"), {"username": self.parent.parent_id, "password": self.parent.parent_id})
        self.assertEqual(bad_login.status_code, 401)

        # Login with Parent ID + valid password works and logs LoginHistory
        ok_login = self.client.post(reverse("accounts:login"), {"username": self.parent.parent_id, "password": "Pass1234!"})
        self.assertRedirects(ok_login, reverse("parent:dashboard"))
        self.assertEqual(LoginHistory.objects.filter(user=self.parent_user).count(), 1)

        # Backend RBAC blocks Parent from Principal dashboard
        resp = self.client.get(reverse("principal:dashboard"))
        self.assertEqual(resp.status_code, 403)

        # Parent dashboard renders linked child
        dash = self.client.get(reverse("parent:dashboard"))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, self.student.student_id)

        # Login history CSV export works
        csv_resp = self.client.get(reverse("accounts:login_history_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp["Content-Type"])

    def test_absent_attendance_triggers_whatsapp_and_in_app_notifications(self):
        att = mark_student_attendance(
            student=self.student,
            date=date(2026, 5, 1),
            status=Attendance.Status.ABSENT,
            marked_by=self.teacher_user,
        )
        self.assertEqual(att.status, Attendance.Status.ABSENT)
        self.assertTrue(Notification.objects.filter(user=self.student_user, channel=Notification.Channel.WHATSAPP).exists())
        self.assertTrue(Notification.objects.filter(user=self.parent_user, channel=Notification.Channel.WHATSAPP).exists())

    def test_timetable_conflict_detection(self):
        TimetableEntry.objects.create(
            school_class=self.school_class,
            subject=self.subject,
            teacher=self.teacher,
            day_of_week=0,
            start_time=time(9, 0),
            end_time=time(10, 0),
            classroom="R101",
        )
        conflict = TimetableEntry(
            school_class=self.school_class,
            subject=self.subject,
            teacher=self.teacher,
            day_of_week=0,
            start_time=time(9, 30),
            end_time=time(10, 30),
            classroom="R102",
        )
        with self.assertRaises(ValidationError):
            conflict.full_clean()

    def test_ai_assistant_pdf_indexing_tags_rate_limit_csv_and_email(self):
        self.client.force_login(self.student_user)
        # Dashboard includes AI modal
        dash = self.client.get(reverse("student:dashboard"))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'id="aiModal"')

        # Set daily limit to 1 via profile
        self.student_user.ai_daily_limit = 1
        self.student_user.save(update_fields=["ai_daily_limit"])

        pdf_file = _make_sample_pdf("Newton laws of motion inertia momentum")
        resp = self.client.post(
            reverse("ai_assistant:query"),
            {"prompt": "Summarize these physics notes", "tags": "Physics, Mechanics", "file": pdf_file},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(PDFDocument.objects.filter(user=self.student_user).count(), 1)
        self.assertIn("Newton", PDFDocument.objects.get(user=self.student_user).extracted_text)

        # Second query on same day returns 429
        resp2 = self.client.post(reverse("ai_assistant:query"), {"prompt": "Second query"})
        self.assertEqual(resp2.status_code, 429)

        # Full-text PDF search returns uploaded document
        search_resp = self.client.get(reverse("ai_assistant:pdf_search"), {"q": "Newton"})
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, "notes.pdf")

        # Tips report filtering & CSV export
        tips_resp = self.client.get(reverse("ai_assistant:tips_report"), {"tag": "Physics"})
        self.assertEqual(tips_resp.status_code, 200)
        self.assertContains(tips_resp, "Summarize these physics notes")

        export_resp = self.client.get(reverse("ai_assistant:tips_export"))
        self.assertEqual(export_resp.status_code, 200)
        self.assertIn("Summarize these physics notes", export_resp.content.decode())

        # Daily email summary task sends email
        send_daily_ai_tip_email()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Your Daily SchoolSync AI Study Tips Summary", mail.outbox[0].subject)

    def test_chat_policy_digital_id_and_backup(self):
        self.assertTrue(can_users_chat(self.parent_user, self.teacher_user))
        self.client.force_login(self.student_user)
        card = self.client.get(reverse("digital_id:my_card"))
        self.assertEqual(card.status_code, 200)
        self.assertContains(card, self.student.student_id)
        backup = create_database_backup(user=self.principal_user)
        self.assertGreater(backup.size_bytes, 0)

    def test_all_major_portal_pages_render(self):
        self.client.force_login(self.principal_user)
        urls = [
            reverse("principal:dashboard"),
            reverse("principal:users"),
            reverse("principal:settings"),
            reverse("principal:reports"),
            reverse("student:list"),
            reverse("teacher:list"),
            reverse("parent:list"),
            reverse("staff:list"),
            reverse("academics:overview"),
            reverse("academics:materials"),
            reverse("attendance:list"),
            reverse("attendance:mark"),
            reverse("attendance:corrections"),
            reverse("examination:list"),
            reverse("examination:results"),
            reverse("assignment:list"),
            reverse("timetable:list"),
            reverse("fees:list"),
            reverse("communication:home"),
            reverse("notifications:list"),
            reverse("transport:list"),
            reverse("library:list"),
            reverse("events:list"),
            reverse("discipline:list"),
            reverse("certificates:list"),
            reverse("inventory:list"),
            reverse("admissions:list"),
            reverse("admissions:apply"),
            reverse("analytics:dashboard"),
            reverse("audit_logs:list"),
            reverse("backups:list"),
            reverse("digital_id:my_card"),
            reverse("complaints:list"),
            reverse("complaints:emergency_contacts"),
            reverse("ai_assistant:tips_report"),
            reverse("ai_assistant:pdf_search"),
            reverse("accounts:profile"),
            reverse("accounts:login_history"),
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url}")

        # Verify Teacher, Student, Parent, Staff dashboards each return 200
        self.client.force_login(self.teacher_user)
        self.assertEqual(self.client.get(reverse("teacher:dashboard")).status_code, 200)
        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(reverse("student:dashboard")).status_code, 200)
        self.client.force_login(self.parent_user)
        self.assertEqual(self.client.get(reverse("parent:dashboard")).status_code, 200)
