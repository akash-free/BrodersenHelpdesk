from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.models import Department
from notifications.models import Notification
from .forms import (
    TicketForm, TicketAssignForm, TicketStatusForm, TicketCommentForm,
    CategoryForm, TicketFilterForm, TicketAttachmentForm,
)
from .models import Ticket, Category, TicketAssignment, log_history


def _visible_tickets(user):
    """Role-based ticket visibility."""
    if user.is_admin_role:
        return Ticket.objects.all()
    if user.is_developer_role:
        return Ticket.objects.filter(assignments__developer=user).distinct()
    return Ticket.objects.filter(created_by=user)


@login_required
def ticket_list_view(request):
    tickets = _visible_tickets(request.user).select_related('department', 'category', 'created_by')

    form = TicketFilterForm(request.GET or None)
    if form.is_valid():
        q = form.cleaned_data.get('q')
        status = form.cleaned_data.get('status')
        priority = form.cleaned_data.get('priority')
        department = form.cleaned_data.get('department')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')

        if q:
            tickets = tickets.filter(
                models_q(q)
            )
        if status:
            tickets = tickets.filter(status=status)
        if priority:
            tickets = tickets.filter(priority=priority)
        if department:
            tickets = tickets.filter(department_id=department)
        if date_from:
            tickets = tickets.filter(created_at__date__gte=date_from)
        if date_to:
            tickets = tickets.filter(created_at__date__lte=date_to)

    form.fields['department'].widget.choices = [('', 'All Departments')] + [
        (d.id, d.name) for d in Department.objects.filter(is_active=True)
    ]

    paginator = Paginator(tickets, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'tickets/ticket_list.html', {
        'page_obj': page_obj, 'tickets': page_obj.object_list, 'filter_form': form,
    })


def models_q(q):
    from django.db.models import Q
    return Q(ticket_number__icontains=q) | Q(subject__icontains=q) | Q(created_by__first_name__icontains=q) | Q(created_by__username__icontains=q)


@login_required
def ticket_create_view(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        files = request.FILES.getlist('attachments')
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            ticket.save()
            for f in files:
                from .models import TicketAttachment
                TicketAttachment.objects.create(ticket=ticket, file=f, uploaded_by=request.user)
            log_history(ticket, request.user, 'Ticket Created')
            messages.success(request, f'Ticket {ticket.ticket_number} created successfully.')
            return redirect('tickets:detail', pk=ticket.pk)
    else:
        form = TicketForm()
    return render(request, 'tickets/ticket_form.html', {'form': form, 'title': 'Create Ticket'})


@login_required
def ticket_edit_view(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    if not ticket.can_edit(request.user):
        messages.error(request, 'This ticket can no longer be edited (already assigned).')
        return redirect('tickets:detail', pk=pk)
    if request.method == 'POST':
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            log_history(ticket, request.user, 'Ticket Updated')
            messages.success(request, 'Ticket updated successfully.')
            return redirect('tickets:detail', pk=pk)
    else:
        form = TicketForm(instance=ticket)
    return render(request, 'tickets/ticket_form.html', {'form': form, 'title': f'Edit {ticket.ticket_number}'})


@login_required
def ticket_detail_view(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related('department', 'category', 'created_by'), pk=pk
    )
    user = request.user
    # Access control
    if not (user.is_admin_role or ticket.created_by == user or
            ticket.assignments.filter(developer=user).exists()):
        messages.error(request, 'You do not have permission to view this ticket.')
        return redirect('tickets:list')

    comment_form = TicketCommentForm()
    status_form = TicketStatusForm(initial={'status': ticket.status})
    assign_form = TicketAssignForm()

    if request.method == 'POST':
        if 'add_comment' in request.POST:
            comment_form = TicketCommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = ticket
                comment.user = user
                comment.save()
                log_history(ticket, user, 'Comment Added')
                _notify_ticket_participants(ticket, user, f'New comment on {ticket.ticket_number}')
                messages.success(request, 'Comment added.')
                return redirect('tickets:detail', pk=pk)

        elif 'assign_ticket' in request.POST and user.is_admin_role:
            assign_form = TicketAssignForm(request.POST)
            if assign_form.is_valid():
                assignment = assign_form.save(commit=False)
                assignment.ticket = ticket
                assignment.assigned_by = user
                assignment.save()
                ticket.status = Ticket.Status.ASSIGNED
                ticket.priority = assignment.priority
                ticket.save()
                log_history(ticket, user, f'Assigned to {assignment.developer}')
                Notification.objects.create(
                    user=assignment.developer, ticket=ticket,
                    message=f'Ticket {ticket.ticket_number} has been assigned to you.'
                )
                messages.success(request, f'Ticket assigned to {assignment.developer}.')
                return redirect('tickets:detail', pk=pk)

        elif 'change_status' in request.POST and (user.is_admin_role or ticket.assignments.filter(developer=user).exists()):
            status_form = TicketStatusForm(request.POST)
            if status_form.is_valid():
                new_status = status_form.cleaned_data['status']
                old_status = ticket.status
                ticket.status = new_status
                if new_status == Ticket.Status.RESOLVED:
                    ticket.resolved_at = timezone.now()
                if new_status == Ticket.Status.CLOSED:
                    ticket.closed_at = timezone.now()
                ticket.save()
                log_history(ticket, user, f'Status changed from {old_status} to {new_status}')
                _notify_ticket_participants(ticket, user, f'Ticket {ticket.ticket_number} status changed to {ticket.get_status_display()}')
                messages.success(request, 'Status updated.')
                return redirect('tickets:detail', pk=pk)

        elif 'upload_attachment' in request.POST:
            attach_form = TicketAttachmentForm(request.POST, request.FILES)
            if attach_form.is_valid():
                attachment = attach_form.save(commit=False)
                attachment.ticket = ticket
                attachment.uploaded_by = user
                attachment.save()
                log_history(ticket, user, 'Attachment Uploaded')
                messages.success(request, 'File uploaded.')
                return redirect('tickets:detail', pk=pk)

    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'comments': ticket.comments.select_related('user'),
        'history': ticket.history.select_related('user'),
        'attachments': ticket.attachments.all(),
        'assignment': ticket.current_assignment,
        'comment_form': comment_form,
        'status_form': status_form,
        'assign_form': assign_form,
        'attachment_form': TicketAttachmentForm(),
        'can_edit_ticket': ticket.can_edit(user),
    })


def _notify_ticket_participants(ticket, actor, message):
    recipients = set()
    recipients.add(ticket.created_by)
    for a in ticket.assignments.all():
        recipients.add(a.developer)
    recipients.discard(actor)
    for r in recipients:
        Notification.objects.create(user=r, ticket=ticket, message=message)


# ---------------------------------------------------------------------
# ADMIN: CATEGORY MANAGEMENT
# ---------------------------------------------------------------------
@login_required
@admin_required
def category_list_view(request):
    categories = Category.objects.all()
    return render(request, 'tickets/category_list.html', {'categories': categories})


@login_required
@admin_required
def category_create_view(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully.')
            return redirect('tickets:category_list')
    else:
        form = CategoryForm()
    return render(request, 'tickets/category_form.html', {'form': form, 'title': 'Add Category'})


@login_required
@admin_required
def category_edit_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully.')
            return redirect('tickets:category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'tickets/category_form.html', {'form': form, 'title': 'Edit Category'})


@login_required
@admin_required
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully.')
        return redirect('tickets:category_list')
    return render(request, 'tickets/category_confirm_delete.html', {'category': category})
