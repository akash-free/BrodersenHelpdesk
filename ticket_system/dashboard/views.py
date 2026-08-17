import json
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from accounts.models import User, Department
from tickets.models import Ticket, TicketHistory


@login_required
def dashboard_index_view(request):
    user = request.user
    if user.is_admin_role:
        return admin_dashboard(request)
    if user.is_developer_role:
        return developer_dashboard(request)
    return employee_dashboard(request)


def admin_dashboard(request):
    today = timezone.now().date()
    tickets = Ticket.objects.all()

    cards = {
        'total_users': User.objects.exclude(role=User.Role.ADMIN).count(),
        'total_developers': User.objects.filter(role=User.Role.DEVELOPER).count(),
        'open_tickets': tickets.filter(status=Ticket.Status.NEW).count(),
        'assigned_tickets': tickets.filter(status=Ticket.Status.ASSIGNED).count(),
        'in_progress': tickets.filter(status=Ticket.Status.IN_PROGRESS).count(),
        'resolved': tickets.filter(status=Ticket.Status.RESOLVED).count(),
        'closed': tickets.filter(status=Ticket.Status.CLOSED).count(),
        'high_priority': tickets.filter(priority__in=[Ticket.Priority.HIGH, Ticket.Priority.CRITICAL]).count(),
        'today_tickets': tickets.filter(created_at__date=today).count(),
    }

    dept_data = list(
        tickets.values('department__name').annotate(total=Count('id')).order_by('-total')
    )
    status_data = list(
        tickets.values('status').annotate(total=Count('id')).order_by('-total')
    )

    monthly_qs = (
        tickets.annotate(month=TruncMonth('created_at'))
        .values('month').annotate(total=Count('id')).order_by('month')
    )
    monthly_data = [
        {'month': m['month'].strftime('%b %Y'), 'total': m['total']}
        for m in monthly_qs if m['month']
    ]

    recent_tickets = tickets.select_related('department', 'category', 'created_by')[:10]
    recent_activities = TicketHistory.objects.select_related('ticket', 'user')[:10]

    context = {
        'cards': cards,
        'dept_labels': json.dumps([d['department__name'] for d in dept_data]),
        'dept_values': json.dumps([d['total'] for d in dept_data]),
        'status_labels': json.dumps([dict(Ticket.Status.choices).get(s['status'], s['status']) for s in status_data]),
        'status_values': json.dumps([s['total'] for s in status_data]),
        'monthly_labels': json.dumps([m['month'] for m in monthly_data]),
        'monthly_values': json.dumps([m['total'] for m in monthly_data]),
        'recent_tickets': recent_tickets,
        'recent_activities': recent_activities,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


def employee_dashboard(request):
    user = request.user
    tickets = Ticket.objects.filter(created_by=user)
    cards = {
        'my_open_tickets': tickets.exclude(status__in=[Ticket.Status.CLOSED, Ticket.Status.RESOLVED]).count(),
        'resolved_tickets': tickets.filter(status=Ticket.Status.RESOLVED).count(),
        'closed_tickets': tickets.filter(status=Ticket.Status.CLOSED).count(),
    }
    recent_tickets = tickets.select_related('department', 'category')[:10]
    return render(request, 'dashboard/user_dashboard.html', {'cards': cards, 'recent_tickets': recent_tickets})


def developer_dashboard(request):
    user = request.user
    today = timezone.now().date()
    tickets = Ticket.objects.filter(assignments__developer=user).distinct()
    cards = {
        'assigned_tickets': tickets.count(),
        'in_progress': tickets.filter(status=Ticket.Status.IN_PROGRESS).count(),
        'completed': tickets.filter(status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED]).count(),
        'pending': tickets.filter(status=Ticket.Status.ASSIGNED).count(),
        'today_assigned': tickets.filter(assignments__assigned_date__date=today).count(),
    }
    recent_tickets = tickets.select_related('department', 'category')[:10]
    return render(request, 'dashboard/developer_dashboard.html', {'cards': cards, 'recent_tickets': recent_tickets})
