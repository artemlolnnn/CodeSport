"""
URL configuration for LearnPrograms project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from LearnApp import views
from django.contrib import admin
from django.urls import path
from LearnApp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.login_view, name='login'),
    path('home/', views.home, name='home'),
    path('problems/', views.problems, name='problems'),
    path('problems/my-problems/', views.user_problems, name='user_problems'),
    path('problems/create/', views.create_problem, name='create_problem'),
    path('problems/<int:problem_id>/test-cases/', views.add_test_cases, name='add_test_cases'),
    path('test-cases/<int:test_case_id>/edit/', views.edit_test_case, name='edit_test_case'),
    path('test-cases/<int:test_case_id>/delete/', views.delete_test_case, name='delete_test_case'),
    path('problems/<int:problem_id>/solutions/', views.add_solutions, name='add_solutions'),
    path('solutions/<int:solution_id>/delete/', views.delete_solution, name='delete_solution'),
    path('problems/<int:problem_id>/', views.problem_detail, name='problem_detail'),
    path('problems/<int:problem_id>/submit/', views.submit_solution, name='submit_solution'),
    path('problem/<int:problem_id>/delete/', views.delete_problem, name='delete_problem'),
    path('submission/<int:submission_id>/', views.submission_result, name='submission_result'),
    path('contests/', views.contests, name='contests'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('about/', views.about, name='about'),
    path('profile/', views.profile, name='profile'),
    path('profile/<str:username>/', views.profile, name='profile_by_username'),
    path('profile/<str:username>/', views.profile, name='user_profile'),
    path('submissions/', views.submissions, name='submissions'),
    path('logout/', views.logout, name='logout'),
    path('organizations/', views.my_organizations, name='my_organizations'),
    path('organizations/create/', views.create_organization, name='create_organization'),
    path('organizations/join/', views.join_organization, name='join_organization'),
    path('organizations/<int:org_id>/dashboard/', views.org_dashboard, name='org_dashboard'),
    #-----Компании-----#
    path('jobs/', views.vacancy_list, name='vacancy_list'), # Все вакансии, нужно придумать как их добавлять
    path('jobs/create/', views.create_vacancy, name='create_vacancy'),
    path('jobs/<int:vacancy_id>/', views.vacancy_detail, name='vacancy_detail'),
    path('jobs/<int:vacancy_id>/start-test/', views.start_test, name='start_test'),
    path('jobs/<int:vacancy_id>/submit-resume/', views.submit_resume, name='submit_resume'),
    path('jobs/my/', views.my_vacancies, name='my_vacancies'),
    path('jobs/<int:vacancy_id>/edit/', views.edit_vacancy, name='edit_vacancy'),
    #------------------#
    path('control-panel/', views.admin_panel, name='admin_panel'),
    path('control-panel/delete-problem/<int:problem_id>/', views.delete_problem, name='delete_problem'),
    path('control-panel/delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('control-panel/toggle-staff/<int:user_id>/', views.toggle_staff, name='toggle_staff'),
    path('control-panel/edit-problem/<int:problem_id>/', views.edit_problem, name='edit_problem'),
    path('request-verification/', views.request_verification, name='request_verification'),
    path('verify-user/<str:token>/<str:action>/', views.verify_user_action, name='verify_user_action'),
    path('admin-panel/verify/<int:profile_id>/', views.process_verification, name='process_verification'),
]