from django import forms
from .models import Ticket, TicketAssignment, TicketComment, TicketAttachment, Category


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['subject', 'description', 'department', 'category', 'priority']
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Short summary of the issue'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe the issue in detail'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
        }


class TicketAttachmentForm(forms.ModelForm):
    class Meta:
        model = TicketAttachment
        fields = ['file']
        widgets = {'file': forms.ClearableFileInput(attrs={'class': 'form-control'})}


TicketAttachmentFormSet = forms.modelformset_factory(
    TicketAttachment, form=TicketAttachmentForm, extra=3, can_delete=False
)


class TicketAssignForm(forms.ModelForm):
    class Meta:
        model = TicketAssignment
        fields = ['developer', 'expected_completion_date', 'priority', 'remarks']
        widgets = {
            'developer': forms.Select(attrs={'class': 'form-select'}),
            'expected_completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from accounts.models import User
        self.fields['developer'].queryset = User.objects.filter(role=User.Role.DEVELOPER, is_active=True)


class TicketStatusForm(forms.Form):
    status = forms.ChoiceField(choices=Ticket.Status.choices, widget=forms.Select(attrs={'class': 'form-select'}))


class TicketCommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ['comment']
        widgets = {
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Add a comment...'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class TicketFilterForm(forms.Form):
    q = forms.CharField(required=False, widget=forms.TextInput(
        attrs={'class': 'form-control', 'placeholder': 'Search ticket #, subject...'}))
    status = forms.ChoiceField(required=False, choices=[('', 'All Status')] + list(Ticket.Status.choices),
                                widget=forms.Select(attrs={'class': 'form-select'}))
    priority = forms.ChoiceField(required=False, choices=[('', 'All Priority')] + list(Ticket.Priority.choices),
                                  widget=forms.Select(attrs={'class': 'form-select'}))
    department = forms.CharField(required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
