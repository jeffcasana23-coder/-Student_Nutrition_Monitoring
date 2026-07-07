from students.models import GuidanceCounselor, Student


def get_default_counselor():
    return GuidanceCounselor.objects.select_related('user').first()


def assign_default_counselor(student):
    """Assign the school's default counselor so new students appear in counselor views."""
    if student.assigned_counselor_id:
        return student.assigned_counselor
    counselor = get_default_counselor()
    if counselor:
        student.assigned_counselor = counselor
        student.save(update_fields=['assigned_counselor'])
    return counselor


def sync_unassigned_students(counselor=None):
    """Attach students without a counselor to the default guidance counselor."""
    counselor = counselor or get_default_counselor()
    if not counselor:
        return 0
    return Student.objects.filter(assigned_counselor__isnull=True).update(
        assigned_counselor=counselor,
    )
