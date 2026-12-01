from django.db import transaction
from django.utils import timezone


def generate_unique_code(prefix: str, model_cls, field_name: str, year: int | None = None, width: int = 4) -> str:
    """Generate sequential unique identifiers like PAR-2026-0001, STU-2026-0001."""
    year = year or timezone.now().year
    pattern = f"{prefix}-{year}-"
    with transaction.atomic():
        existing = (
            model_cls.objects.filter(**{f"{field_name}__startswith": pattern})
            .order_by(f"-{field_name}")
            .values_list(field_name, flat=True)
            .first()
        )
        next_num = 1
        if existing:
            try:
                next_num = int(existing.split("-")[-1]) + 1
            except (ValueError, IndexError):
                next_num = model_cls.objects.filter(**{f"{field_name}__startswith": pattern}).count() + 1
        candidate = f"{pattern}{next_num:0{width}d}"
        while model_cls.objects.filter(**{field_name: candidate}).exists():
            next_num += 1
            candidate = f"{pattern}{next_num:0{width}d}"
        return candidate
