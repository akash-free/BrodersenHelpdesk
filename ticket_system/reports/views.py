import csv

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import render

from accounts.decorators import admin_required
from accounts.models import User
from tickets.models import Ticket


@login_required
@admin_required
def report_dashboard_view(request):
    tickets = Ticket.objects.all()
    monthly_qs = (
        tickets.annotate(month=TruncMonth('created_at'))
        .values('month').annotate(total=Count('id')).order_by('month')
    )
    monthly_report = [
        {'month': m['month'].strftime('%b %Y'), 'total': m['total']}
        for m in monthly_qs if m['month']
    ]
    context = {
        'open_count': tickets.filter(status=Ticket.Status.NEW).count(),
        'closed_count': tickets.filter(status=Ticket.Status.CLOSED).count(),
        'department_report': tickets.values('department__name').annotate(total=Count('id')).order_by('-total'),
        'developer_report': tickets.filter(assignments__isnull=False)
            .values('assignments__developer__first_name', 'assignments__developer__username')
            .annotate(total=Count('id', distinct=True)).order_by('-total'),
        'monthly_report': monthly_report,
    }
    return render(request, 'reports/report_dashboard.html', context)


def _filtered_tickets(request):
    tickets = Ticket.objects.select_related('department', 'category', 'created_by').all()
    status = request.GET.get('status')
    department = request.GET.get('department')
    if status:
        tickets = tickets.filter(status=status)
    if department:
        tickets = tickets.filter(department_id=department)
    return tickets


@login_required
@admin_required
def export_csv_view(request):
    tickets = _filtered_tickets(request)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="ticket_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Ticket Number', 'Subject', 'Department', 'Category', 'Priority', 'Status', 'Created By', 'Created At'])
    for t in tickets:
        writer.writerow([t.ticket_number, t.subject, t.department.name, t.category.name,
                          t.get_priority_display(), t.get_status_display(),
                          t.created_by.get_full_name() or t.created_by.username,
                          t.created_at.strftime('%Y-%m-%d %H:%M')])
    return response


@login_required
@admin_required
def export_excel_view(request):
    try:
        import openpyxl
        from openpyxl.styles import Font
    except ImportError:
        return HttpResponse('openpyxl is required for Excel export. Install it with: pip install openpyxl', status=500)

    tickets = _filtered_tickets(request)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Tickets'
    headers = ['Ticket Number', 'Subject', 'Department', 'Category', 'Priority', 'Status', 'Created By', 'Created At']
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for t in tickets:
        ws.append([t.ticket_number, t.subject, t.department.name, t.category.name,
                   t.get_priority_display(), t.get_status_display(),
                   t.created_by.get_full_name() or t.created_by.username,
                   t.created_at.strftime('%Y-%m-%d %H:%M')])
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="ticket_report.xlsx"'
    wb.save(response)
    return response


@login_required
@admin_required
def export_pdf_view(request):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
    except ImportError:
        return HttpResponse('reportlab is required for PDF export. Install it with: pip install reportlab', status=500)

    tickets = _filtered_tickets(request)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="ticket_report.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4))
    data = [['Ticket #', 'Subject', 'Department', 'Category', 'Priority', 'Status', 'Created By', 'Created At']]
    for t in tickets:
        data.append([t.ticket_number, t.subject[:40], t.department.name, t.category.name,
                     t.get_priority_display(), t.get_status_display(),
                     t.created_by.get_full_name() or t.created_by.username,
                     t.created_at.strftime('%Y-%m-%d %H:%M')])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
    ]))
    doc.build([table])
    return response
