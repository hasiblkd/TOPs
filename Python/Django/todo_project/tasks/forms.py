"""Forms for creating and updating tasks and categories."""

from django import forms
from .models import Category, Task


class CategoryForm(forms.ModelForm):
    """Form for creating and editing user-scoped categories."""

    COLOR_PRESETS = [
        ('#6366F1', 'Indigo'),
        ('#0EA5E9', 'Sky'),
        ('#8B5CF6', 'Violet'),
        ('#22C55E', 'Emerald'),
        ('#F59E0B', 'Amber'),
        ('#EF4444', 'Rose'),
        ('#EC4899', 'Pink'),
        ('#64748B', 'Slate'),
    ]

    class Meta:
        model = Category
        fields = ['name', 'color']
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'e.g., Work, Personal, Fitness',
                    'maxlength': 80,
                }
            ),
            'color': forms.TextInput(
                attrs={
                    'type': 'color',
                    'class': 'form-control form-control-color',
                    'title': 'Choose category badge color',
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = (self.cleaned_data.get('name') or '').strip()
        if not name:
            raise forms.ValidationError('Please enter a category name.')
        if self.user is not None:
            qs = Category.objects.filter(user=self.user, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(
                    f'A category named "{name}" already exists.'
                )
        return name


class TaskForm(forms.ModelForm):
    """Form for creating and updating user-scoped tasks."""

    class Meta:
        model = Task
        fields = [
            'title',
            'description',
            'category',
            'priority',
            'status',
            'due_date',
            'due_time',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'What needs to get done?',
                    'maxlength': 200,
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Add notes, links, or acceptance criteria...',
                }
            ),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'due_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'due_time': forms.TimeInput(
                attrs={'class': 'form-control', 'type': 'time'}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'No Category'
        if user is not None:
            self.fields['category'].queryset = Category.objects.filter(user=user)
        else:
            self.fields['category'].queryset = Category.objects.none()

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()
        if not title:
            raise forms.ValidationError('Task title is required.')
        return title

    def clean(self):
        cleaned_data = super().clean()
        due_date = cleaned_data.get('due_date')
        due_time = cleaned_data.get('due_time')
        category = cleaned_data.get('category')

        if due_time and not due_date:
            self.add_error(
                'due_time',
                'Please choose a due date before setting a due time.',
            )

        if category and self.user and category.user_id != self.user.id:
            self.add_error(
                'category',
                'Selected category does not belong to your account.',
            )

        return cleaned_data
