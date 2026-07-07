from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from accounts.services.audit_service import log_audit
from ai_services.models import FoodRecognition
from ai_services.services.food_recognition_service import detect_foods
from core.mixins import role_required
from nutrition.models import MealLog
from nutrition.services.summary_service import refresh_daily_record
from students.models import Student


@role_required('student')
def food_recognition(request):
    profile, _ = Student.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action', 'upload')

        if action == 'confirm':
            recognition_id = request.POST.get('recognition_id')
            recognition = get_object_or_404(
                FoodRecognition, pk=recognition_id, student=profile, status=FoodRecognition.STATUS_PENDING,
            )
            meal_type = request.POST.get('meal_type', 'lunch')
            items = recognition.detected_items or []
            if items:
                try:
                    selected_index = int(request.POST.get('selected_item', 0))
                except (TypeError, ValueError):
                    selected_index = 0
                selected_index = min(max(selected_index, 0), len(items) - 1)
                best_item = items[selected_index]
                calories = int(request.POST.get(f'calories_{selected_index}', best_item.get('calories', 0)))
                meal_log = MealLog.objects.create(
                    student=profile,
                    meal_type=meal_type,
                    food_name=best_item.get('name', 'Unknown').title(),
                    food_group=best_item.get('food_group', ''),
                    calories=calories,
                    protein_g=Decimal(str(best_item.get('protein_g', 0))),
                    carbs_g=Decimal(str(best_item.get('carbs_g', 0))),
                    fat_g=Decimal(str(best_item.get('fat_g', 0))),
                    source=MealLog.SOURCE_AI,
                )
                recognition.meal_log = meal_log
            recognition.status = FoodRecognition.STATUS_CONFIRMED
            recognition.save()
            refresh_daily_record(profile)
            log_audit(request, 'food_recognition_confirmed', 'FoodRecognition', recognition.pk)
            messages.success(request, 'Meal log saved from food recognition.')
            return redirect('nutrition_tracking')

        if action == 'reject':
            recognition_id = request.POST.get('recognition_id')
            recognition = get_object_or_404(FoodRecognition, pk=recognition_id, student=profile)
            recognition.status = FoodRecognition.STATUS_REJECTED
            recognition.save()
            messages.info(request, 'Recognition discarded.')
            return redirect('food_recognition')

        uploaded = request.FILES.get('image')
        if not uploaded:
            messages.error(request, 'Please select an image to upload.')
            return redirect('food_recognition')

        try:
            items, confidence, model_used = detect_foods(uploaded)
        except ValidationError as exc:
            messages.error(request, str(exc))
            return redirect('food_recognition')

        uploaded.seek(0)
        best_item = max(items, key=lambda i: float(i.get('confidence', 0))) if items else None
        display_items = items[:5]
        recognition = FoodRecognition.objects.create(
            student=profile,
            image=uploaded,
            detected_items=items,
            confidence=Decimal(str(best_item['confidence'] if best_item else confidence)),
            model_used=model_used,
            status=FoodRecognition.STATUS_PENDING,
        )
        log_audit(request, 'food_recognition_upload', 'FoodRecognition', recognition.pk)
        return render(request, 'ai_services/food_recognition_confirm.html', {
            'recognition': recognition,
            'items': display_items,
            'best_item': best_item,
            'sidebar_role': 'student',
            'active_page': 'food_recognition',
        })

    recent = FoodRecognition.objects.filter(student=profile).order_by('-created_at')[:5]
    return render(request, 'ai_services/food_recognition.html', {
        'recent': recent,
        'sidebar_role': 'student',
        'active_page': 'food_recognition',
    })
