from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from core.mixins import role_required
from guidance.models import Consultation, GuidanceNote
from nutrition.services.summary_service import get_daily_summary
from recommendations.services.recommendation_service import RecommendationService
from students.models import Student


@role_required('student')
def recommendations(request):
    profile, _ = Student.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        RecommendationService.generate(profile)
        messages.success(request, 'New recommendations generated based on your profile, BMI, and food log.')
        return redirect('recommendations')

    master, advice_items = RecommendationService.get_active_plan(profile)
    daily_record, todays_meals = get_daily_summary(profile, timezone.localdate())
    latest_health = profile.health_records.first()
    input_features = RecommendationService._gather_inputs(profile)
    has_plan = bool(master or advice_items)

    calorie_pct = 0
    if master and master.calorie_target:
        calorie_pct = min(int(daily_record.total_calories / master.calorie_target * 100), 100)

    protein_pct = 0
    if master and master.protein_target_g:
        protein_pct = min(int(float(daily_record.protein_g) / float(master.protein_target_g) * 100), 100)

    water_pct = 0
    if master and master.water_target_ml:
        water_pct = min(int(daily_record.water_ml / master.water_target_ml * 100), 100)

    counselor_notes = GuidanceNote.objects.filter(
        student=profile, is_private=False,
    ).select_related('counselor__user')[:10]

    upcoming_consultations = Consultation.objects.filter(
        student=profile,
        status=Consultation.STATUS_SCHEDULED,
        scheduled_at__gte=timezone.now(),
    ).select_related('counselor__user').order_by('scheduled_at')[:5]

    return render(request, 'recommendations.html', {
        'master': master,
        'advice_items': advice_items,
        'profile': profile,
        'daily_record': daily_record,
        'latest_health': latest_health,
        'input_features': input_features,
        'todays_meals': todays_meals,
        'has_plan': has_plan,
        'calorie_pct': calorie_pct,
        'protein_pct': protein_pct,
        'water_pct': water_pct,
        'active_count': len(advice_items) + (1 if master else 0),
        'counselor_notes': counselor_notes,
        'upcoming_consultations': upcoming_consultations,
    })
