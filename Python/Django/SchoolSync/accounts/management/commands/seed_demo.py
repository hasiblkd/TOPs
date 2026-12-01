from datetime import date, time, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import Role, User
from academics.models import AcademicSession, ClassSubject, SchoolClass, Section, Subject
from assignment.models import Assignment
from examination.models import ExamCategory, Examination, ExamSubject, Question
from fees.models import FeeStructure
from parent.models import Parent, ParentStudent
from principal.models import SchoolSetting
from staff.models import Staff
from student.models import Student
from teacher.models import Teacher
from timetable.models import TimetableEntry


class Command(BaseCommand):
    help = "Seed SchoolSync with default roles and sample users for all 5 portals."

    def handle(self, *args, **options):
        for code, label in Role.Code.choices:
            Role.objects.get_or_create(code=code, defaults={"name": label})
        SchoolSetting.objects.get_or_create(pk=1, defaults={"school_name": "SchoolSync Academy"})

        session, _ = AcademicSession.objects.get_or_create(
            name="2026-2027",
            defaults={"start_date": date(2026, 4, 1), "end_date": date(2027, 3, 31), "is_current": True},
        )
        cls, _ = SchoolClass.objects.get_or_create(
            code="G10", defaults={"name": "Grade 10", "academic_session": session, "order": 10}
        )
        sec, _ = Section.objects.get_or_create(school_class=cls, name="A", defaults={"capacity": 40})
        math, _ = Subject.objects.get_or_create(code="MATH101", defaults={"name": "Mathematics"})
        sci, _ = Subject.objects.get_or_create(code="SCI101", defaults={"name": "Science"})

        # Principal
        p_user, created = User.objects.get_or_create(
            email="principal@schoolsync.local",
            defaults={"first_name": "Elena", "last_name": "Vance", "is_staff": True, "is_superuser": True},
        )
        if created:
            p_user.set_password("Admin@12345")
            p_user.save()
        p_user.add_role(Role.Code.PRINCIPAL)

        # Teacher
        t_user, created = User.objects.get_or_create(
            email="teacher@schoolsync.local",
            defaults={"first_name": "Marcus", "last_name": "Reed", "phone": "+15550001001"},
        )
        if created:
            t_user.set_password("Teacher@123")
            t_user.save()
        t_user.add_role(Role.Code.TEACHER)
        teacher, _ = Teacher.objects.get_or_create(
            user=t_user, defaults={"qualification": "M.Sc. Mathematics", "experience_years": 6, "specialization": "Mathematics"}
        )
        sec.class_teacher = teacher
        sec.save(update_fields=["class_teacher"])
        ClassSubject.objects.get_or_create(school_class=cls, subject=math, defaults={"teacher": teacher})
        ClassSubject.objects.get_or_create(school_class=cls, subject=sci, defaults={"teacher": teacher})

        # Student
        s_user, created = User.objects.get_or_create(
            email="student@schoolsync.local",
            defaults={"first_name": "Aarav", "last_name": "Sharma", "phone": "+15550002001"},
        )
        if created:
            s_user.set_password("Student@123")
            s_user.save()
        s_user.add_role(Role.Code.STUDENT)
        student, _ = Student.objects.get_or_create(
            user=s_user, defaults={"school_class": cls, "section": sec, "roll_number": "101"}
        )

        # Parent
        par_user, created = User.objects.get_or_create(
            email="parent@schoolsync.local",
            defaults={"first_name": "Meera", "last_name": "Sharma", "phone": "+15550003001"},
        )
        if created:
            par_user.set_password("Parent@123")
            par_user.save()
        par_user.add_role(Role.Code.PARENT)
        parent, _ = Parent.objects.get_or_create(user=par_user, defaults={"occupation": "Architect"})
        ParentStudent.objects.get_or_create(
            parent=parent,
            student=student,
            defaults={"relationship_type": ParentStudent.Relationship.MOTHER, "is_primary": True, "is_verified": True},
        )

        # Staff
        st_user, created = User.objects.get_or_create(
            email="staff@schoolsync.local",
            defaults={"first_name": "Rohan", "last_name": "Mehta", "phone": "+15550004001"},
        )
        if created:
            st_user.set_password("Staff@123")
            st_user.save()
        st_user.add_role(Role.Code.STAFF)
        staff, _ = Staff.objects.get_or_create(
            user=st_user, defaults={"department": "Accounts & Admissions", "designation": "Coordinator"}
        )

        # Sample academic artifacts
        TimetableEntry.objects.get_or_create(
            school_class=cls,
            section=sec,
            subject=math,
            teacher=teacher,
            day_of_week=0,
            start_time=time(9, 0),
            end_time=time(10, 0),
            defaults={"classroom": "Room 101"},
        )
        Assignment.objects.get_or_create(
            title="Quadratic Equations Worksheet",
            school_class=cls,
            subject=math,
            defaults={
                "description": "Solve exercises 1 to 10 from Chapter 4.",
                "due_date": timezone.now() + timedelta(days=5),
                "created_by": t_user,
            },
        )
        FeeStructure.objects.get_or_create(
            title="Term 1 Tuition Fee",
            academic_session=session,
            school_class=cls,
            defaults={"amount": 15000, "due_date": date.today() + timedelta(days=30), "late_fine": 250},
        )
        cat, _ = ExamCategory.objects.get_or_create(name="Unit Test")
        exam, _ = Examination.objects.get_or_create(
            name="Mid-Term Quiz",
            academic_session=session,
            school_class=cls,
            defaults={
                "category": cat,
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=7),
                "is_online": True,
                "is_published": True,
                "duration_minutes": 15,
            },
        )
        es, _ = ExamSubject.objects.get_or_create(
            examination=exam,
            subject=math,
            defaults={"exam_date": date.today(), "max_marks": 10, "passing_marks": 4},
        )
        Question.objects.get_or_create(
            exam_subject=es,
            text="What is the value of 7 * 8?",
            defaults={"question_type": Question.QuestionType.MCQ, "options": ["54", "56", "58", "64"], "correct_answer": "56", "marks": 5},
        )

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready!\n"
            f"  Principal: principal@schoolsync.local / Admin@12345\n"
            f"  Teacher:   {teacher.teacher_id} (or teacher@schoolsync.local) / Teacher@123\n"
            f"  Student:   {student.student_id} (or student@schoolsync.local) / Student@123\n"
            f"  Parent:    {parent.parent_id} (or parent@schoolsync.local) / Parent@123\n"
            f"  Staff:     {staff.staff_id} (or staff@schoolsync.local) / Staff@123"
        ))
