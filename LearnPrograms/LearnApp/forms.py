# forms.py
from django import forms
from django.conf import settings
from .models import Problem, Submission, TestCase, Solution, Vacancy


class ProblemForm(forms.ModelForm):
    class Meta:
        model = Problem
        fields = ['title', 'description', 'difficulty', 'time_limit', 'memory_limit', 'template_code']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 10, 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'difficulty': forms.Select(attrs={'class': 'form-control'}),
            'time_limit': forms.NumberInput(attrs={'class': 'form-control'}),
            'memory_limit': forms.NumberInput(attrs={'class': 'form-control'}),
            'template_code': forms.Textarea(attrs={'rows': 10, 'class': 'form-control code-editor'}),
        }

    def clean_time_limit(self):
        value = self.cleaned_data.get('time_limit')
        if value is None or not (1 <= value <= 10):
            raise forms.ValidationError(
                'Ограничение по времени: от 1 до 10 секунд.')
        return value

    def clean_memory_limit(self):
        value = self.cleaned_data.get('memory_limit')
        if value is None or not (64 <= value <= 512):
            raise forms.ValidationError(
                'Ограничение по памяти: от 64 до 512 МБ.')
        return value

class TestCaseForm(forms.ModelForm):
    class Meta:
        model = TestCase
        fields = ['description', 'input', 'expected_output', 'is_public', 'order']
        widgets = {
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Simple case, Edge case, Large input'}),
            'input': forms.Textarea(attrs={'rows': 3, 'class': 'form-control font-monospace', 'placeholder': 'Enter test input...'}),
            'expected_output': forms.Textarea(attrs={'rows': 3, 'class': 'form-control font-monospace', 'placeholder': 'Enter expected output...'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
        labels = {
            'is_public': 'Make this test case visible to users',
        }

    def _check_size(self, field):
        value = self.cleaned_data.get(field) or ''
        limit = getattr(settings, 'JUDGE_MAX_CASE_BYTES', 262144)
        if len(value.encode('utf-8')) > limit:
            raise forms.ValidationError(
                f'Значение больше допустимых {limit} байт.')
        return value

    def clean_input(self):
        return self._check_size('input')

    def clean_expected_output(self):
        return self._check_size('expected_output')

class SolutionForm(forms.ModelForm):
    class Meta:
        model = Solution
        fields = ['code', 'language', 'is_public']
        widgets = {
            'code': forms.Textarea(attrs={'rows': 10, 'class': 'form-control code-editor'}),
            'language': forms.Select(attrs={'class': 'form-control'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ['code', 'language']
        widgets = {
            'code': forms.Textarea(attrs={'rows': 15, 'class': 'form-control code-editor'}),
            'language': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_code(self):
        code = self.cleaned_data.get('code') or ''
        limit = getattr(settings, 'JUDGE_MAX_CODE_BYTES', 65536)
        if len(code.encode('utf-8')) > limit:
            raise forms.ValidationError(
                f'Код больше допустимых {limit} байт.')
        return code

class ProblemEditForm(forms.ModelForm):
    class Meta:
        model = Problem
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название задачи',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 12,
                'placeholder': 'Условие задачи…',
            }),
        }
        labels = {
            'title': 'Название',
            'description': 'Описание',
        }

class VacancyForm(forms.ModelForm):
    class Meta:
        model = Vacancy
        fields = ['title', 'description', 'salary', 'work_format', 'problems', 'time_limit_hours']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Опишите требования к кандидату...'}),
            # Добавляем класс select2-problems для стилизации поиска
            'problems': forms.SelectMultiple(attrs={'class': 'select2-problems form-control'}),
            'time_limit_hours': forms.NumberInput(attrs={'min': 1}),
        }