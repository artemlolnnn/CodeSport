from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
import random
import string
import uuid

def generate_invite_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

class Organization(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название класса/школы")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_orgs', verbose_name="Учитель (владелец)")
    invite_code = models.CharField(max_length=6, unique=True, default=generate_invite_code)
    is_active = models.BooleanField(default=True, verbose_name="Оплачен / Активен")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class OrganizationMember(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='org_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('organization', 'user')

    def __str__(self):
        return f"{self.user.username} в {self.organization.name}"

class Problem(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES)
    time_limit = models.IntegerField(default=1, help_text="Time limit in seconds")
    memory_limit = models.IntegerField(default=256, help_text="Memory limit in MB")
    template_code = models.TextField(blank=True, help_text="Initial code template for users")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='problems', verbose_name="Для класса (если приватная)")
    
    def __str__(self):
        return self.title
    
    @property
    def accepted_submissions(self):
        return self.submissions.filter(verdict='accepted')
    
    def is_owner(self, user):
        return self.author == user
    
    def public_test_cases(self):
        return self.test_cases.filter(is_public=True)
    
    def test_cases_count(self):
        return self.test_cases.count()

class TestCase(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='test_cases')
    input = models.TextField(help_text="Input data for the test case")
    expected_output = models.TextField(help_text="Expected output for the test case")
    is_public = models.BooleanField(default=False, help_text="Whether the test case is shown to users")
    order = models.IntegerField(default=0, help_text="Order of test case execution")
    description = models.CharField(max_length=200, blank=True, help_text="Brief description of the test case")
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        if self.description:
            return f"Test case: {self.description}"
        return f"Test case {self.order} for {self.problem.title}"

class Submission(models.Model):
    VERDICT_CHOICES = [
        ('accepted', 'Accepted'),
        ('wrong_answer', 'Wrong Answer'),
        ('time_limit_exceeded', 'Time Limit Exceeded'),
        ('memory_limit_exceeded', 'Memory Limit Exceeded'),
        ('runtime_error', 'Runtime Error'),
        ('compile_error', 'Compilation Error'),
    ]
    
    LANGUAGE_CHOICES = [
        ('python', 'Python'),
        ('cpp', 'C++'),
        ('java', 'Java'),
    ]

    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.TextField()
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES)
    verdict = models.CharField(max_length=40, choices=VERDICT_CHOICES, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    execution_time = models.FloatField(null=True, blank=True)
    test_cases_passed = models.IntegerField(default=0)
    total_test_cases = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} - {self.problem.title}"

    def calculate_score(self):
        if self.total_test_cases > 0:
            return (self.test_cases_passed / self.total_test_cases) * 100
        return 0
    
    class Meta:
        ordering = ['-submitted_at']

class Solution(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='solutions')
    code = models.TextField(help_text="Correct solution code")
    language = models.CharField(max_length=20, choices=Submission.LANGUAGE_CHOICES)
    is_public = models.BooleanField(default=False, help_text="Whether the solution is shown to users")
    
    def __str__(self):
        return f"Solution for {self.problem.title} in {self.language}"

class UserProfile(models.Model):
    STATUS_CHOICES = [
        ('none', 'Not requested'),
        ('pending', 'Pending review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    is_verified = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='none'
    )
    verification_requested_at = models.DateTimeField(null=True, blank=True)
    verification_processed_at = models.DateTimeField(null=True, blank=True)
    verification_token = models.CharField(max_length=64, blank=True, default='')

    def __str__(self):
        return f'{self.user.username} — {self.verification_status}'


@receiver(post_save, sender=User)
def _ensure_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


class Company(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название компании")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_companies')
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)

    def __str__(self):
        return self.name


class Vacancy(models.Model):
    WORK_FORMAT_CHOICES = [
        ('remote', 'Удаленно'),
        ('office', 'Офис'),
        ('hybrid', 'Гибрид'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='vacancies')
    title = models.CharField(max_length=200, verbose_name="Название вакансии")
    description = models.TextField(verbose_name="Описание и требования")
    salary = models.CharField(max_length=100, blank=True, verbose_name="Зарплата")

    # НОВОЕ ПОЛЕ:
    work_format = models.CharField(max_length=20, choices=WORK_FORMAT_CHOICES, default='remote',
                                   verbose_name="Формат работы")

    problems = models.ManyToManyField('Problem', blank=True, verbose_name="Задачи для теста")
    time_limit_hours = models.IntegerField(default=24, verbose_name="Время на тест (часов)")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.company.name})"


class JobApplication(models.Model):
    STATUS_CHOICES = [
        ('testing', 'Проходит тест'),
        ('applied', 'Резюме отправлено'),
        ('review', 'На рассмотрении'),
        ('invited', 'Приглашен на собеседование'),
        ('rejected', 'Отказ'),
    ]

    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_applications')

    # Время, когда пользователь нажал "Начать тест"
    test_started_at = models.DateTimeField(null=True, blank=True)

    # Данные резюме
    resume_text = models.TextField(blank=True, verbose_name="О себе / Сопроводительное письмо")
    resume_file = models.FileField(upload_to='resumes/', null=True, blank=True, verbose_name="Файл резюме (PDF)")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='testing')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('vacancy', 'applicant')  # Один отклик на одну вакансию

    def __str__(self):
        return f"{self.applicant.username} -> {self.vacancy.title}"