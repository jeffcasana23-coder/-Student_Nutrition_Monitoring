from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_bmi_pdf(student):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title='BMI Report')
    styles = getSampleStyleSheet()
    elements = []

    name = student.user.get_full_name() or student.user.username
    elements.append(Paragraph(f'<b>NutriMate BMI Report</b>', styles['Title']))
    elements.append(Paragraph(f'Student: {name}', styles['Normal']))
    elements.append(Paragraph(
        f'Current BMI: {student.bmi} ({student.bmi_category}) | '
        f'Height: {student.height_cm} cm | Weight: {student.weight_kg} kg',
        styles['Normal'],
    ))
    elements.append(Spacer(1, 16))

    data = [['Date', 'Weight (kg)', 'Height (cm)', 'BMI', 'Category']]
    for entry in student.bmi_history.all()[:25]:
        data.append([
            entry.recorded_at.strftime('%Y-%m-%d'),
            str(entry.weight_kg),
            str(entry.height_cm),
            str(entry.bmi),
            entry.bmi_category,
        ])

    if len(data) == 1:
        data.append(['—', '—', '—', str(student.bmi), student.bmi_category])

    table = Table(data, colWidths=[90, 80, 80, 60, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E7D32')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F7FAF7')]),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer


def bmi_pdf_response(student):
    buffer = build_bmi_pdf(student)
    name = (student.user.get_full_name() or student.user.username).replace(' ', '_')
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="bmi_report_{name}.pdf"'
    return response


def build_food_log_excel(student):
    from nutrition.models import MealLog

    wb = Workbook()
    ws = wb.active
    ws.title = 'Food Log'

    headers = ['Date', 'Meal Type', 'Food Name', 'Food Group', 'Calories', 'Protein (g)', 'Carbs (g)', 'Fat (g)']
    ws.append(headers)

    for meal in MealLog.objects.filter(student=student).order_by('-logged_at'):
        ws.append([
            meal.logged_at.strftime('%Y-%m-%d %H:%M'),
            meal.get_meal_type_display(),
            meal.food_name,
            meal.food_group,
            meal.calories,
            float(meal.protein_g),
            float(meal.carbs_g),
            float(meal.fat_g),
        ])

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def food_log_excel_response(student):
    buffer = build_food_log_excel(student)
    name = (student.user.get_full_name() or student.user.username).replace(' ', '_')
    response = HttpResponse(
        buffer.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="food_log_{name}.xlsx"'
    return response
