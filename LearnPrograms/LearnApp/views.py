import secrets
from datetime import datetime, timedelta
from functools import wraps

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.models import Group, User
from django.contrib import messages
from django.http import HttpResponse, JsonResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .judge.runner import execute, judge_ready, unavailable_reason
from .models import *
from .forms import *
import json
import os, re, sys, tempfile, logging

import time

from .utils.throttle import (get_client_ip, throttle, gen_code,
                       code_is_fresh, bump_attempt,
                       CODE_TTL, MAX_CODE_ATTEMPTS)

import signal as _signal

# ДЛЯ КОДА
DEFAULT_LIMITS = dict(mem_mb=256, fsize_mb=16, nproc=32)
JAVA_LIMITS    = dict(mem_mb=512, fsize_mb=16, nproc=64)
COMPILE_LIMITS = dict(mem_mb=1024, fsize_mb=64, nproc=128)

logger = logging.getLogger(__name__)

# ДЛЯ ЗАШИТЫ ОТ СПАМА
ACTION_LIMITS = {
    'login':              (5,  60),    # 5 логинов / мин с IP
    'signup':             (5,  300),   # 5 регистраций / 5 мин с IP
    'verify_signup':      (10, 300),
    'verify_login':       (10, 300),
    'resend_signup_code': (3,  300),
    'resend_login_code':  (3,  300),
    'forgot_password':    (3,  600),
    'reset_password':     (10, 600),
    'resend_reset_code':  (3,  600),
}

EMAIL_ACTIONS = {
    'signup', 'resend_signup_code', 'resend_login_code',
    'forgot_password', 'resend_reset_code',
}
EMAIL_LIMIT = (3, 600)   # 3 письма / 10 мин на адрес

# 3 посылки в минуту на пользователя: каждая компилируется и выполняется.
SUBMIT_LIMIT = (3, 60)

# Имя пользователя: 3-32 символа, буквы/цифры и @ . + - _
USERNAME_RE = re.compile(r'^[A-Za-z0-9_@.+-]{3,32}$')

# Служебные имена нельзя занимать при регистрации.
RESERVED_USERNAMES = {
    'codesupportofficial', 'admin', 'administrator',
    'support', 'moderator', 'root',
}

SIGNUP_SESSION_KEYS = ('verification_code', 'signup_data',
                       'verification_time', 'signup_code_attempts')
LOGIN_SESSION_KEYS = ('login_verification_code', 'login_user_id',
                      'login_verification_time', 'login_code_attempts')
RESET_SESSION_KEYS = ('reset_code', 'reset_email',
                      'reset_time', 'reset_code_attempts')

ADMIN_EMAIL = getattr(settings, 'SUPPORT_EMAIL', settings.DEFAULT_FROM_EMAIL)

def _clear_session(request, keys):
    for k in keys:
        request.session.pop(k, None)
    request.session.modified = True

def _as_text(value):
    if value is None:
        return ''
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    return str(value)

def _too_many(retry):
    return JsonResponse({
        'success': False,
        'message': f'Слишком много запросов. Повторите через {retry} сек.'
    }, status=429)

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == "POST":
        action = request.POST.get('action')
        ip = get_client_ip(request)

        # --- Лимит по IP для действия ---
        limits = ACTION_LIMITS.get(action)
        if limits:
            allowed, retry = throttle(f'{action}:ip:{ip}', *limits)
            if not allowed:
                return _too_many(retry)

        # --- Отдельный лимит на отправку писем по адресу ---
        if action in EMAIL_ACTIONS:
            email = (request.POST.get('email') or '').strip().lower()
            if email:
                allowed, retry = throttle(f'{action}:email:{email}', *EMAIL_LIMIT)
                if not allowed:
                    return _too_many(retry)

        # ---------------- LOGIN ----------------
        if action == 'login':
            username = (request.POST.get('username') or '').strip()
            password = request.POST.get('password') or ''

            if '@' in username:
                user_obj = User.objects.filter(email__iexact=username).first()
                if user_obj:
                    username = user_obj.username

            user = authenticate(request, username=username, password=password)
            if user is None:
                # Не раскрываем, существует ли аккаунт
                return JsonResponse({
                    'success': False,
                    'message': 'Неверный логин/email или пароль.'
                })

            # Дополнительный лимит по конкретному пользователю
            allowed, retry = throttle(f'login:user:{user.id}', 10, 300)
            if not allowed:
                return _too_many(retry)

            verification_code = gen_code()
            request.session['login_verification_code'] = verification_code
            request.session['login_user_id'] = user.id
            request.session['login_verification_time'] = timezone.now().isoformat()
            request.session['login_code_attempts'] = 0
            request.session.modified = True

            try:
                send_mail(
                    'Verify Your Login - CodeSport',
                    f'Your login verification code is: {verification_code}\n\n'
                    f'This code will expire in 10 minutes.\n\n'
                    f'If you did not attempt to login, please ignore this email.',
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
            except Exception:
                _clear_session(request, LOGIN_SESSION_KEYS)
                return JsonResponse({
                    'success': False,
                    'message': 'Не удалось отправить код. Попробуйте позже.'
                })

            # Пароль больше НЕ уходит клиенту и НЕ лежит в сессии
            return JsonResponse({
                'requires_verification': True,
                'username': username,
                'email': user.email,
            })

        # ---------------- SIGNUP ----------------
        elif action == 'signup':
            username = (request.POST.get('username') or '').strip()
            email = (request.POST.get('email') or '').strip().lower()
            password = request.POST.get('password') or ''
            confirm_password = request.POST.get('confirm_password') or ''

            if not username or not email or not password:
                return JsonResponse({'success': False, 'message': 'Заполните все поля.'})
            if not USERNAME_RE.match(username):
                return JsonResponse({
                    'success': False,
                    'message': 'Имя: 3–32 символа, буквы, цифры и @ . + - _'
                })
            if username.lower() in RESERVED_USERNAMES:
                return JsonResponse({'success': False,
                                     'message': 'Это имя зарезервировано.'})
            if password != confirm_password:
                return JsonResponse({'success': False, 'message': 'Пароли не совпадают.'})
            try:
                validate_password(password, User(username=username, email=email))
            except ValidationError as exc:
                return JsonResponse({'success': False,
                                     'message': ' '.join(exc.messages)})
            if User.objects.filter(username__iexact=username).exists():
                return JsonResponse({'success': False, 'message': 'Имя пользователя занято.'})
            if User.objects.filter(email__iexact=email).exists():
                return JsonResponse({'success': False, 'message': 'Email уже зарегистрирован.'})

            verification_code = gen_code()
            request.session['verification_code'] = verification_code
            request.session['signup_data'] = {
                'username': username,
                'email': email,
                # Храним ХЭШ, а не открытый пароль
                'password_hash': make_password(password),
            }
            request.session['verification_time'] = datetime.now().isoformat()
            request.session['signup_code_attempts'] = 0
            request.session.modified = True

            try:
                send_mail(
                    'Verify Your Email - CodeSport',
                    f'Your verification code is: {verification_code}\n\n'
                    f'This code will expire in 10 minutes.',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                )
            except Exception:
                _clear_session(request, SIGNUP_SESSION_KEYS)
                return JsonResponse({
                    'success': False,
                    'message': 'Не удалось отправить письмо. Попробуйте позже.'
                })

            return JsonResponse({'success': True, 'email': email, 'username': username})

        # ---------------- VERIFY SIGNUP ----------------
        elif action == 'verify_signup':
            verification_code = (request.POST.get('verification_code') or '').strip()
            signup_data = request.session.get('signup_data')
            stored_code = request.session.get('verification_code')

            if not stored_code or not signup_data:
                return JsonResponse({
                    'success': False,
                    'message': 'Сессия истекла. Зарегистрируйтесь заново.'
                })

            if not code_is_fresh(request.session, 'verification_time'):
                _clear_session(request, SIGNUP_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Код истёк.'})

            if bump_attempt(request.session, 'signup_code_attempts') > MAX_CODE_ATTEMPTS:
                _clear_session(request, SIGNUP_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Слишком много попыток.'})

            if not secrets.compare_digest(verification_code, stored_code):
                return JsonResponse({'success': False, 'message': 'Неверный код.'})

            try:
                user = User(
                    username=signup_data['username'],
                    email=signup_data['email'],
                )
                user.password = signup_data['password_hash']
                user.save()
            except Exception:
                return JsonResponse({'success': False, 'message': 'Не удалось создать аккаунт.'})

            _clear_session(request, SIGNUP_SESSION_KEYS)
            auth_login(request, user)
            return JsonResponse({'success': True, 'redirect_url': '/home/'})

        # ---------------- VERIFY LOGIN ----------------
        elif action == 'verify_login':
            verification_code = (request.POST.get('verification_code') or '').strip()
            stored_code = request.session.get('login_verification_code')
            user_id = request.session.get('login_user_id')

            if not stored_code or not user_id:
                return JsonResponse({
                    'success': False,
                    'message': 'Сессия истекла. Войдите заново.'
                })

            if not code_is_fresh(request.session, 'login_verification_time'):
                _clear_session(request, LOGIN_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Код истёк.'})

            if bump_attempt(request.session, 'login_code_attempts') > MAX_CODE_ATTEMPTS:
                _clear_session(request, LOGIN_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Слишком много попыток.'})

            if not secrets.compare_digest(verification_code, stored_code):
                return JsonResponse({'success': False, 'message': 'Неверный код.'})

            user = User.objects.filter(id=user_id).first()
            if user is None:
                _clear_session(request, LOGIN_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Ошибка входа.'})

            _clear_session(request, LOGIN_SESSION_KEYS)
            auth_login(request, user)
            return JsonResponse({'success': True, 'redirect_url': '/home/'})

        # ---------------- RESEND SIGNUP CODE ----------------
        elif action == 'resend_signup_code':
            signup_data = request.session.get('signup_data')
            if not signup_data:
                return JsonResponse({'success': False, 'message': 'Сессия истекла.'})

            verification_code = gen_code()
            request.session['verification_code'] = verification_code
            request.session['verification_time'] = datetime.now().isoformat()
            request.session['signup_code_attempts'] = 0
            request.session.modified = True

            try:
                send_mail(
                    'Verify Your Email - CodeSport',
                    f'Your new verification code is: {verification_code}\n\n'
                    f'This code will expire in 10 minutes.',
                    settings.DEFAULT_FROM_EMAIL,
                    [signup_data['email']],
                    fail_silently=False,
                )
            except Exception:
                return JsonResponse({'success': False, 'message': 'Не удалось отправить письмо.'})

            return JsonResponse({'success': True, 'message': 'Код отправлен.'})

        # ---------------- RESEND LOGIN CODE ----------------
        elif action == 'resend_login_code':
            user_id = request.session.get('login_user_id')
            if not user_id:
                return JsonResponse({'success': False, 'message': 'Сессия истекла.'})

            user = User.objects.filter(id=user_id).first()
            if user is None:
                _clear_session(request, LOGIN_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Ошибка.'})

            verification_code = gen_code()
            request.session['login_verification_code'] = verification_code
            request.session['login_verification_time'] = datetime.now().isoformat()
            request.session['login_code_attempts'] = 0
            request.session.modified = True

            try:
                send_mail(
                    'Verify Your Login - CodeSport',
                    f'Your new login verification code is: {verification_code}\n\n'
                    f'This code will expire in 10 minutes.',
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
            except Exception:
                return JsonResponse({'success': False, 'message': 'Не удалось отправить письмо.'})

            return JsonResponse({'success': True, 'message': 'Код отправлен.'})

        # ---------------- FORGOT PASSWORD ----------------
        elif action == 'forgot_password':
            email = (request.POST.get('email') or '').strip().lower()
            user = User.objects.filter(email__iexact=email).first()

            if user:
                reset_code = gen_code()
                request.session['reset_code'] = reset_code
                request.session['reset_email'] = email
                request.session['reset_time'] = datetime.now().isoformat()
                request.session['reset_code_attempts'] = 0
                request.session.modified = True

                try:
                    send_mail(
                        'Password Reset - CodeSport',
                        f'Your password reset code is: {reset_code}\n\n'
                        f'This code will expire in 10 minutes.',
                        settings.DEFAULT_FROM_EMAIL,
                        [email],
                        fail_silently=False,
                    )
                except Exception:
                    _clear_session(request, RESET_SESSION_KEYS)
                    # Всё равно отвечаем success — не палим существование email
                    return JsonResponse({'success': True, 'email': email})

            # Единый ответ независимо от существования аккаунта
            return JsonResponse({'success': True, 'email': email})

        # ---------------- RESET PASSWORD ----------------
        elif action == 'reset_password':
            verification_code = (request.POST.get('verification_code') or '').strip()
            email = (request.POST.get('email') or '').strip().lower()
            new_password = request.POST.get('new_password') or ''

            stored_code = request.session.get('reset_code')
            stored_email = request.session.get('reset_email')

            if not stored_code or not stored_email:
                return JsonResponse({'success': False, 'message': 'Сессия истекла.'})
            if stored_email != email:
                return JsonResponse({'success': False, 'message': 'Неверный email.'})
            if not code_is_fresh(request.session, 'reset_time'):
                _clear_session(request, RESET_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Код истёк.'})
            if bump_attempt(request.session, 'reset_code_attempts') > MAX_CODE_ATTEMPTS:
                _clear_session(request, RESET_SESSION_KEYS)
                return JsonResponse({'success': False, 'message': 'Слишком много попыток.'})
            if not secrets.compare_digest(verification_code, stored_code):
                return JsonResponse({'success': False, 'message': 'Неверный код.'})

            user = User.objects.filter(email__iexact=email).first()
            if user is None:
                return JsonResponse({'success': False, 'message': 'Ошибка.'})

            try:
                validate_password(new_password, user)
            except ValidationError as exc:
                return JsonResponse({'success': False,
                                     'message': ' '.join(exc.messages)})

            user.set_password(new_password)
            user.save()
            _clear_session(request, RESET_SESSION_KEYS)
            return JsonResponse({'success': True, 'message': 'Пароль обновлён.'})

        # ---------------- RESEND RESET CODE ----------------
        elif action == 'resend_reset_code':
            email = (request.POST.get('email') or '').strip().lower()
            stored_email = request.session.get('reset_email')

            if not stored_email or stored_email != email:
                # Не подтверждаем существование адреса
                return JsonResponse({'success': True, 'message': 'Код отправлен.'})

            reset_code = gen_code()
            request.session['reset_code'] = reset_code
            request.session['reset_time'] = datetime.now().isoformat()
            request.session['reset_code_attempts'] = 0
            request.session.modified = True

            try:
                send_mail(
                    'Password Reset - CodeSport',
                    f'Your new password reset code is: {reset_code}\n\n'
                    f'This code will expire in 10 minutes.',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                )
            except Exception:
                return JsonResponse({'success': False, 'message': 'Не удалось отправить письмо.'})

            return JsonResponse({'success': True, 'message': 'Код отправлен.'})

    return render(request, 'start/login.html')

def home(request):
    return render(request, 'main/home.html')


def is_support_official(user):
    """Администратор панели: суперпользователь или участник служебной группы.

    Права больше не привязаны к имени пользователя: имя можно занять
    при регистрации, и такая проверка давала бы полный доступ.
    """
    if not getattr(user, 'is_authenticated', False):
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name=settings.CODESPORT_ADMIN_GROUP).exists()


@login_required
@require_POST
def process_verification(request, profile_id):
    if not is_support_official(request.user):
        return JsonResponse({'success': False, 'message': 'Access denied'}, status=403)

    profile = get_object_or_404(UserProfile, id=profile_id)
    if profile.verification_status != 'pending':
        return JsonResponse({'success': False, 'message': 'Not pending'})

    action = request.POST.get('action')
    if action == 'approve':
        profile.is_verified = True
        profile.verification_status = 'approved'
    elif action == 'deny':
        profile.is_verified = False
        profile.verification_status = 'rejected'
    else:
        return JsonResponse({'success': False, 'message': 'Invalid action'})

    profile.verification_processed_at = timezone.now()
    profile.verification_token = ''
    profile.save()
    return JsonResponse({'success': True})

def verify_user_action(request, token, action):
    if not request.user.is_authenticated or not is_support_official(request.user):
        return render(request, 'main/verify_user_login_required.html', status=403)

    if action not in ('approve', 'deny'):
        return HttpResponse('Invalid action', status=400)

    profile = get_object_or_404(UserProfile, verification_token=token)

    if profile.verification_status != 'pending':
        return render(request, 'main/verify_user_already.html',
                      {'profile': profile}, status=400)

    if request.method == 'POST':
        if action == 'approve':
            profile.is_verified = True
            profile.verification_status = 'approved'
        else:
            profile.is_verified = False
            profile.verification_status = 'rejected'

        profile.verification_processed_at = timezone.now()
        profile.verification_token = ''
        profile.save()
        messages.success(request, f'Verification {profile.verification_status} for {profile.user.username}.')
        return redirect('admin_panel')

    return render(request, 'main/verify_user_confirm.html', {
        'profile': profile,
        'target_user': profile.user,
        'action': action,
    })

@login_required
@require_POST
def request_verification(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if is_support_official(request.user):
        return JsonResponse({'success': False, 'message': 'Admin is already trusted.'})

    if profile.verification_status == 'pending':
        return JsonResponse({'success': False,
                             'message': 'Your request is already pending review.'})

    if profile.verification_status == 'rejected':
        return JsonResponse({'success': False,
                             'message': 'Your previous request was rejected. Contact the admin.'})

    if profile.is_verified:
        return JsonResponse({'success': False, 'message': 'You are already verified.'})

    token = secrets.token_urlsafe(48)
    profile.verification_token = token
    profile.verification_status = 'pending'
    profile.verification_requested_at = timezone.now()
    profile.save()

    approve_url = request.build_absolute_uri(
        reverse('verify_user_action', args=[token, 'approve'])
    )
    deny_url = request.build_absolute_uri(
        reverse('verify_user_action', args=[token, 'deny'])
    )

    body = (
        f'User "{request.user.username}" (id={request.user.id}, '
        f'email={request.user.email}) is requesting verification '
        f'to upload problems.\n\n'
        f'Approve: {approve_url}\n'
        f'Deny:    {deny_url}\n\n'
        f'You can also process this from the admin panel.'
    )

    try:
        send_mail(
            f'[CodeSport] Verification request: {request.user.username}',
            body,
            settings.DEFAULT_FROM_EMAIL,
            ["codesportsupport@gmail.com"],
            fail_silently=False,
        )
    except Exception as e:
        profile.verification_status = 'none'
        profile.verification_token = ''
        profile.verification_requested_at = None
        profile.save()
        return JsonResponse({'success': False,
                             'message': f'Failed to send email: {e}'})

    return JsonResponse({'success': True,
                         'message': 'Verification request sent. Please wait for approval.'})


def require_verified(view_func):
    """Block problem uploads unless the user is verified (admin bypasses)."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if is_support_official(request.user):
            return view_func(request, *args, **kwargs)

        profile = UserProfile.objects.filter(user=request.user).first()
        if not profile or not profile.is_verified:
            messages.error(
                request,
                'You must be verified before uploading problems. '
                'Request verification from your profile page.'
            )
            return redirect('profile_by_username', username=request.user.username)

        return view_func(request, *args, **kwargs)
    return _wrapped

@login_required
def admin_panel(request):
    """Admin panel view - only accessible by CodeSupportOfficial"""
    # Block access if not CodeSupportOfficial
    if not is_support_official(request.user):
        raise PermissionDenied("Access denied. Only CodeSupportOfficial can access this page.")

    total_problems = Problem.objects.count()
    total_users = User.objects.count()
    total_submissions = Submission.objects.count()

    # Additional stats for CodeSupportOfficial
    accepted_submissions = Submission.objects.filter(verdict='accepted').count()
    wrong_submissions = Submission.objects.filter(verdict='wrong_answer').count()
    active_users = User.objects.filter(is_active=True).count()

    all_problems = Problem.objects.all().order_by('-created_at')
    all_users = User.objects.all().order_by('-date_joined')
    recent_submissions = Submission.objects.all().order_by('-submitted_at')[:20]

    pending_verifications = UserProfile.objects.filter(
        verification_status='pending'
    ).select_related('user').order_by('verification_requested_at')

    context = {
        'total_problems': total_problems,
        'total_users': total_users,
        'total_submissions': total_submissions,
        'accepted_submissions': accepted_submissions,
        'wrong_submissions': wrong_submissions,
        'active_users': active_users,
        'all_problems': all_problems,
        'all_users': all_users,
        'recent_submissions': recent_submissions,
        'is_support_official': True,
        'pending_verifications': pending_verifications,
    }

    return render(request, 'main/admin_panel.html', context)


@login_required
def delete_problem(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)

    if request.user == problem.author or request.user.is_superuser:
        if request.method == 'POST':
            problem.delete()
            messages.success(request, f'Задача "{problem.title}" успешно удалена.')
            return redirect('problems')
        else:
            messages.error(request, 'Неверный метод запроса.')
    else:
        messages.error(request, 'У вас нет прав на удаление этой задачи.')

    return redirect('problem_detail', problem_id=problem.id)

@login_required
@require_POST
def delete_user(request, user_id):
    """Delete a user (CodeSupportOfficial only)"""
    if not is_support_official(request.user):
        return JsonResponse({'success': False, 'message': 'Access denied'}, status=403)

    try:
        user = User.objects.get(id=user_id)
        if user.is_superuser or user == request.user:
            return JsonResponse({'success': False,
                                 'message': 'Cannot delete this account.'})
        user.delete()
        return JsonResponse({'success': True})
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'User not found'})


@login_required
@require_POST
def toggle_staff(request, user_id):
    """Выдать или забрать доступ к панели управления."""
    if not is_support_official(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Access denied.'
        }, status=403)

    try:
        user = User.objects.get(id=user_id)

        if user.is_superuser:
            return JsonResponse({
                'success': False,
                'message': 'Cannot modify a superuser account.'
            })
        if user == request.user:
            return JsonResponse({
                'success': False,
                'message': 'Cannot change your own admin status.'
            })

        admin_group, _ = Group.objects.get_or_create(
            name=settings.CODESPORT_ADMIN_GROUP)
        if user.groups.filter(name=admin_group.name).exists():
            user.groups.remove(admin_group)
            user.is_staff = user.is_superuser
            granted = False
        else:
            user.groups.add(admin_group)
            user.is_staff = True
            granted = True
        user.save(update_fields=['is_staff'])

        return JsonResponse({
            'success': True,
            'message': f'Admin status {"granted" if granted else "revoked"} for {user.username}',
            'is_staff': user.is_staff
        })

    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'User not found.'
        }, status=404)
    except Exception:
        logger.exception('toggle_staff failed for user_id=%s', user_id)
        return JsonResponse({
            'success': False,
            'message': 'Internal error.'
        }, status=500)


@login_required
def edit_problem(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)

    # Редактировать может автор задачи ИЛИ CodeSupportOfficial
    is_owner = (problem.author == request.user)
    is_admin = is_support_official(request.user)

    if not (is_owner or is_admin):
        raise PermissionDenied("Access denied")

    if request.method == 'POST':
        form = ProblemForm(request.POST, instance=problem)
        if form.is_valid():
            form.save()
            messages.success(request, 'Problem updated successfully!')
            # Куда возвращаем: админа — в админку, автора — на страницу задачи
            if is_owner and not is_admin:
                return redirect('problem_detail', problem_id=problem.id)
            return redirect('admin_panel')
    else:
        form = ProblemForm(instance=problem)

    return render(request, 'main/edit_problem.html', {
        'form': form,
        'problem': problem,
        'is_owner': is_owner,
    })


@login_required
def problems(request):
    problems_list = Problem.objects.all().order_by('-created_at')
    return render(request, 'main/problems.html', {'problems': problems_list})


@login_required
@require_verified
def create_problem(request):
    # 1. Получаем классы, которыми владеет учитель
    my_classes = Organization.objects.filter(owner=request.user)

    if request.method == 'POST':
        form = ProblemForm(request.POST)
        if form.is_valid():
            problem = form.save(commit=False)
            problem.author = request.user

            # 2. Обрабатываем выбранный класс (если он есть в POST-запросе)
            org_id = request.POST.get('organization')
            if org_id:
                try:
                    # БЕЗОПАСНОСТЬ: Ищем класс только среди тех, где owner=request.user
                    # Если хакер подменит ID в коде страницы, он получит ошибку
                    selected_org = Organization.objects.get(id=org_id, owner=request.user)
                    problem.organization = selected_org
                except Organization.DoesNotExist:
                    messages.error(request, "Ошибка: выбранный класс не найден или у вас нет к нему доступа.")
                    return render(request, 'main/create_problem.html', {'form': form, 'my_classes': my_classes})

            problem.save()

            messages.success(request, 'Problem created successfully! Now add test cases and solutions.')
            return redirect('add_test_cases', problem_id=problem.id)
    else:
        form = ProblemForm()

    # 3. Передаем классы в контекст шаблона
    return render(request, 'main/create_problem.html', {
        'form': form,
        'my_classes': my_classes
    })

@login_required
def add_test_cases(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    if problem.author != request.user:
        return HttpResponseForbidden("You don't have permission to add test cases to this problem.")
    
    if request.method == 'POST':
        form = TestCaseForm(request.POST)
        if form.is_valid():
            test_case = form.save(commit=False)
            test_case.problem = problem
            test_case.save()
            messages.success(request, 'Test case added successfully!')
            return redirect('add_test_cases', problem_id=problem.id)
    else:
        next_order = problem.test_cases.count()
        form = TestCaseForm(initial={'order': next_order})
    
    test_cases = TestCase.objects.filter(problem=problem)
    return render(request, 'main/add_test_cases.html', {
        'problem': problem, 
        'form': form, 
        'test_cases': test_cases
    })

@login_required
def edit_test_case(request, test_case_id):
    test_case = get_object_or_404(TestCase, id=test_case_id)
    problem = test_case.problem
    
    if problem.author != request.user:
        return HttpResponseForbidden("You don't have permission to edit this test case.")
    
    if request.method == 'POST':
        form = TestCaseForm(request.POST, instance=test_case)
        if form.is_valid():
            form.save()
            messages.success(request, 'Test case updated successfully!')
            return redirect('add_test_cases', problem_id=problem.id)
    else:
        form = TestCaseForm(instance=test_case)
    
    return render(request, 'main/edit_test_case.html', {
        'form': form,
        'test_case': test_case,
        'problem': problem
    })

@login_required
def delete_test_case(request, test_case_id):
    test_case = get_object_or_404(TestCase, id=test_case_id)
    problem = test_case.problem

    if problem.author != request.user:
        return HttpResponseForbidden("You don't have permission to delete this test case.")
    
    if request.method == 'POST':
        test_case.delete()
        messages.success(request, 'Test case deleted successfully!')
        return redirect('add_test_cases', problem_id=problem.id)
    
    return render(request, 'main/delete_test_case.html', {
        'test_case': test_case,
        'problem': problem
    })

@login_required
def add_solutions(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    is_owner = (problem.author == request.user)

    # Показываем решения только тем, кто решил задачу (и владельцу — всегда)
    has_solved = Submission.objects.filter(
        user=request.user,
        problem=problem,
        verdict='accepted',
    ).exists()

    if request.method == 'POST':
        if not is_owner:
            return HttpResponseForbidden(
                "You don't have permission to add solutions to this problem.")
        form = SolutionForm(request.POST)
        if form.is_valid():
            solution = form.save(commit=False)
            solution.problem = problem
            solution.save()
            messages.success(request, 'Solution added successfully!')
            return redirect('add_solutions', problem_id=problem.id)
    else:
        form = SolutionForm()

    # Ключевое: фильтрация на уровне БД, а не в шаблоне
    if is_owner:
        solutions = Solution.objects.filter(problem=problem)
    elif has_solved:
        solutions = Solution.objects.filter(problem=problem, is_public=True)
    else:
        solutions = Solution.objects.none()

    return render(request, 'main/add_solutions.html', {
        'problem': problem,
        'form': form,
        'solutions': solutions,
        'is_owner': is_owner,
        'has_solved': has_solved,
    })

@login_required
@require_POST
def delete_solution(request, solution_id):
    solution = get_object_or_404(Solution, id=solution_id)

    # Разрешаем удалять только владельцу задачи
    if solution.problem.author != request.user:
        return redirect('problem_detail', problem_id=solution.problem.id)

    problem_id = solution.problem.id
    solution.delete()
    return redirect('add_solutions', problem_id=problem_id)

@login_required
def user_problems(request):
    user_problems = Problem.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'main/user_problems.html', {'problems': user_problems})

@login_required
def problem_detail(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    public_test_cases = TestCase.objects.filter(problem=problem, is_public=True)
    return render(request, 'main/problem_detail.html', {
        'problem': problem,
        'public_test_cases': public_test_cases
    })

def verdict_from_details(details):
    """
    Превращает список результатов по тестам в один вердикт.
    Приоритет — самый «тяжёлый» тип ошибки.
    """
    if not details:
        return 'wrong_answer'

    statuses = [d['status'] for d in details]

    if 'compile_error' in statuses:
        return 'compile_error'

    for d in details:
        st = d['status']
        if st in ('passed', 'skipped'):
            continue
        if st == 'timeout':
            return 'time_limit_exceeded'
        if st == 'error':
            msg = (d.get('output') or '').lower()
            if 'memory limit' in msg or 'sigsegv' in msg:
                return 'memory_limit_exceeded'
            if 'time limit' in msg or 'sigxcpu' in msg:
                return 'time_limit_exceeded'
            return 'runtime_error'
        if st == 'failed':
            return 'wrong_answer'

    # Сюда попадаем, только если не было ни ошибок, ни таймаутов, ни failed.
    # Единственный корректный вердикт в этом случае — accepted.
    return 'accepted'

@login_required
def submit_solution(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    test_cases = TestCase.objects.filter(problem=problem)

    if request.method == 'POST':
        allowed, retry = throttle(f'submit:user:{request.user.id}', *SUBMIT_LIMIT)
        if not allowed:
            messages.error(
                request,
                f'Слишком много посылок. Повторите через {retry} сек.'
            )
            return redirect('problem_detail', problem_id=problem.id)

        if test_cases.count() > settings.JUDGE_MAX_TEST_CASES:
            messages.error(
                request,
                f'В задаче больше {settings.JUDGE_MAX_TEST_CASES} тестов. '
                'Обратитесь к автору задачи.'
            )
            return redirect('problem_detail', problem_id=problem.id)

        if not judge_ready():
            messages.error(request, unavailable_reason())
            return redirect('problem_detail', problem_id=problem.id)

        form = SubmissionForm(request.POST)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.problem = problem
            submission.user = request.user
            submission.total_test_cases = test_cases.count()

            results = run_code(
                submission.code,
                submission.language,
                test_cases,
                time_limit=problem.time_limit,
                memory_limit=problem.memory_limit,
            )
            submission.test_cases_passed = results['passed']
            submission.verdict = verdict_from_details(results['details'])

            print(results['details'])

            verdict_messages = {
                'accepted': 'Все тесты пройдены!',
                'wrong_answer': f'{results["passed"]} из {test_cases.count()} тестов пройдено.',
                'time_limit_exceeded': 'Превышено время выполнения.',
                'memory_limit_exceeded': 'Превышен лимит памяти.',
                'runtime_error': 'Ошибка выполнения программы.',
                'compile_error': 'Ошибка компиляции.',
            }
            tag = 'success' if submission.verdict == 'accepted' else 'warning'
            getattr(messages, tag)(request, verdict_messages[submission.verdict])

            submission.save()
            return redirect('submission_result', submission_id=submission.id)
    else:
        initial_code = problem.template_code if problem.template_code else ''
        form = SubmissionForm(initial={'code': initial_code, 'language': 'python'})

    return render(request, 'main/submit_solution.html', {
        'problem': problem,
        'form': form,
        'test_cases_count': test_cases.count()
    })

@login_required
def submission_result(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id, user=request.user)
    return render(request, 'main/submission_result.html', {'submission': submission})

def _judge_path(temp_dir, name):
    """Путь к файлу внутри контейнера (/box) или на хосте."""
    if getattr(settings, 'JUDGE_USE_DOCKER', True):
        return f'/box/{name}'
    return os.path.join(temp_dir, name)


def run_code(code, language, test_cases, time_limit=5, memory_limit=256):
    test_cases = list(test_cases)[:settings.JUDGE_MAX_TEST_CASES]
    results = {'passed': 0, 'details': []}

    lang = (language or '').lower()
    if lang in ('c++', 'cpp'):
        lang = 'cpp'
    elif lang in ('js', 'javascript'):
        lang = 'javascript'

    # Лимиты задачи, но в разумных пределах: отрицательные и огромные
    # значения из формы не должны ломать судью.
    timeout = min(max(int(time_limit or 5), 1), 10)
    limits = {
        'mem_mb': min(max(int(memory_limit or 256), 64), 512),
        'fsize_mb': 16,
        'nproc': 32,
    }
    images = settings.JUDGE_DOCKER_IMAGES
    compile_timeout = settings.JUDGE_COMPILE_TIMEOUT

    def _normalize_output(s):
        """Единый вид: LF вместо CRLF/CR, без хвостовых пробелов и \n."""
        if not s:
            return ''
        return s.replace('\r\n', '\n').replace('\r', '\n').rstrip()

    def add_detail(tc, status, output, expected=None):
        if expected is None:
            expected = _normalize_output(_as_text(tc.expected_output))
        results['details'].append({
            'test_case': tc.order,
            'status': status,
            'output': output,
            'expected': expected,
        })

    def mark_compile_error(message):
        logger.error("Compile error:\n%s", message)
        for tc in test_cases:
            add_detail(tc, 'compile_error', message)

    def mark_skipped(start, reason='Skipped (previous test failed)'):
        for skipped in test_cases[start:]:
            add_detail(skipped, 'skipped', reason,
                       _normalize_output(_as_text(skipped.expected_output)))

    def run_test(cmd, tc, workdir, run_limits, image):
        expected = _normalize_output(_as_text(tc.expected_output))
        input_data = _as_text(tc.input)

        res = execute(
            cmd, input_data, timeout, workdir,
            image=image,
            mem_mb=run_limits['mem_mb'],
            fsize_mb=run_limits['fsize_mb'],
            nproc=run_limits['nproc'],
        )

        if res.error:
            add_detail(tc, 'error', f'Runtime Error: {res.error}', expected)
            return False
        if res.timed_out:
            add_detail(tc, 'timeout', 'Time Limit Exceeded', expected)
            return False

        output, stderr = res.stdout, res.stderr
        output = _normalize_output(output)

        if res.returncode != 0:
            if res.returncode < 0:
                sig = -res.returncode
                try:
                    name = _signal.Signals(sig).name
                except ValueError:
                    name = f'signal {sig}'
                if name in ('SIGKILL', 'SIGSEGV', 'SIGABRT'):
                    msg = f'Memory Limit Exceeded / killed ({name})'
                elif name == 'SIGXCPU':
                    msg = 'Time Limit Exceeded (CPU)'
                else:
                    msg = f'Killed by {name}'
                add_detail(tc, 'error', msg, expected)
            else:
                err = stderr or output or f'Exit code {res.returncode}'
                add_detail(tc, 'error', err, expected)
            return False
        if output == expected:
            results['passed'] += 1
            add_detail(tc, 'passed', output, expected)
            return True
        add_detail(tc, 'failed', output, expected)
        return False

    def run_interpreted(filename, argv, image):
        with tempfile.TemporaryDirectory(
                prefix='judge_', ignore_cleanup_errors=True) as temp_dir:
            src = os.path.join(temp_dir, filename)
            with open(src, 'w', encoding='utf-8') as f:
                f.write(code)
            os.chmod(src, 0o644)

            cmd = [*argv, _judge_path(temp_dir, filename)]
            for index, tc in enumerate(test_cases):
                if not run_test(cmd, tc, temp_dir, limits, image):
                    mark_skipped(index + 1)
                    break

    # ---------------- Python ----------------
    if lang == 'python':
        run_interpreted('solution.py', ['python3'], images['python'])

    # ---------------- JavaScript ----------------
    elif lang == 'javascript':
        run_interpreted('solution.js', ['node'], images['javascript'])

    # ---------------- C++ ----------------
    elif lang == 'cpp':
        with tempfile.TemporaryDirectory(
                prefix='judge_', ignore_cleanup_errors=True) as temp_dir:
            src = os.path.join(temp_dir, 'solution.cpp')
            with open(src, 'w', encoding='utf-8') as f:
                f.write(code)
            os.chmod(src, 0o644)
            # Пользователь nobody в контейнере должен создать бинарник.
            os.chmod(temp_dir, 0o777)

            res = execute(
                ['g++', '-std=c++17', '-O2', '-pipe', '-fno-asm',
                 _judge_path(temp_dir, 'solution.cpp'),
                 '-o', _judge_path(temp_dir, 'solution')],
                '', compile_timeout, temp_dir,
                image=images['cpp'],
                mem_mb=COMPILE_LIMITS['mem_mb'],
                fsize_mb=COMPILE_LIMITS['fsize_mb'],
                nproc=COMPILE_LIMITS['nproc'],
                writable=True,
            )
            if res.error:
                mark_compile_error(res.error)
                return results
            if res.timed_out:
                mark_compile_error('Compilation Time Limit Exceeded')
                return results
            if res.returncode != 0:
                msg = (res.stderr or res.stdout or 'Compilation failed').strip()
                mark_compile_error(msg)
                return results

            if not getattr(settings, 'JUDGE_USE_DOCKER', True) and os.name != 'nt':
                os.chmod(os.path.join(temp_dir, 'solution'), 0o755)

            exe = _judge_path(temp_dir, 'solution')
            for index, tc in enumerate(test_cases):
                if not run_test([exe], tc, temp_dir, limits, images['cpp']):
                    mark_skipped(index + 1)
                    break

    # ---------------- Java ----------------
    elif lang == 'java':
        with tempfile.TemporaryDirectory(
                prefix='judge_', ignore_cleanup_errors=True) as temp_dir:
            match = (
                re.search(r'public\s+(?:final\s+|abstract\s+)?class\s+(\w+)', code)
                or re.search(r'class\s+(\w+)', code)
            )
            class_name = match.group(1) if match else 'Main'
            src = os.path.join(temp_dir, f'{class_name}.java')

            with open(src, 'w', encoding='utf-8') as f:
                f.write(code)
            os.chmod(temp_dir, 0o777)

            res = execute(
                ['javac', _judge_path(temp_dir, f'{class_name}.java')],
                '', compile_timeout, temp_dir,
                image=images['java'],
                mem_mb=COMPILE_LIMITS['mem_mb'],
                fsize_mb=COMPILE_LIMITS['fsize_mb'],
                nproc=COMPILE_LIMITS['nproc'],
                writable=True,
            )
            if res.error:
                mark_compile_error(res.error)
                return results
            if res.timed_out:
                mark_compile_error('Compilation Time Limit Exceeded')
                return results
            if res.returncode != 0:
                msg = (res.stderr or res.stdout or 'Compilation failed').strip()
                mark_compile_error(msg)
                return results

            in_docker = getattr(settings, 'JUDGE_USE_DOCKER', True)
            classpath = '/box' if in_docker else temp_dir
            tmpdir = '/tmp' if in_docker else temp_dir
            java_limits = dict(limits, mem_mb=max(limits['mem_mb'], 256))
            heap_mb = max(32, java_limits['mem_mb'] // 2)

            java_cmd = [
                'java',
                '-Djava.io.tmpdir=' + tmpdir,
                f'-Xmx{heap_mb}m',
                '-XX:+UseSerialGC',
                '-Xshare:auto',
                '-cp', classpath, class_name,
            ]
            for index, tc in enumerate(test_cases):
                if not run_test(java_cmd, tc, temp_dir, java_limits, images['java']):
                    mark_skipped(index + 1)
                    break

    else:
        raise ValueError(f'Unsupported language: {language}')

    return results


def contests(request):
    return HttpResponse('<h2>WillBeRedacted</h2>')

def leaderboard(request):
    return HttpResponse('<h2>WillBeRedacted</h2>')

def about(request):
    return HttpResponse('<h2>WillBeRedacted</h2>')


@login_required
def profile(request, username=None):
    # If no username is provided, show the current user's profile
    if username:
        profile_user = get_object_or_404(User, username=username)
    else:
        profile_user = request.user

    one_year_ago = timezone.now() - timedelta(days=365)

    # Get user's submissions
    user_submissions = Submission.objects.filter(user=profile_user).order_by('-submitted_at')

    # Calculate statistics
    total_submissions = user_submissions.count()
    accepted_submissions = user_submissions.filter(verdict='accepted').count()

    # Get unique problems solved
    problems_solved = user_submissions.filter(verdict='accepted').values('problem').distinct().count()

    # Calculate acceptance rate
    acceptance_rate = 0
    if total_submissions > 0:
        acceptance_rate = round((accepted_submissions / total_submissions) * 100, 1)

    # Get recent submissions (last 10)
    recent_submissions = user_submissions[:10]

    # Get problems created by this user
    created_problems = Problem.objects.filter(author=profile_user).order_by('-created_at')[:5]

    # Define achievements based on stats
    achievements = []
    if accepted_submissions >= 1:
        achievements.append({'icon': '✅', 'name': 'First Accepted'})
    if accepted_submissions >= 10:
        achievements.append({'icon': '🏆', 'name': '10 Accepted'})
    if accepted_submissions >= 50:
        achievements.append({'icon': '👑', 'name': '50 Accepted'})
    if problems_solved >= 5:
        achievements.append({'icon': '🎯', 'name': '5 Problems Solved'})
    if problems_solved >= 20:
        achievements.append({'icon': '🚀', 'name': '20 Problems Solved'})
    if total_submissions >= 100:
        achievements.append({'icon': '💪', 'name': '100 Submissions'})

    submissions_by_day = (
        Submission.objects.filter(
            user=profile_user,
            submitted_at__gte=one_year_ago
        )
        .annotate(date=TruncDate('submitted_at'))
        .values('date')
        .annotate(count=Count('id'))
    )

    counts_dict = {item['date']: item['count'] for item in submissions_by_day}

    today = timezone.now().date()
    start_date = today - timedelta(days=364)

    heatmap_data = []
    for i in range(365):
        current_date = start_date + timedelta(days=i)
        count = counts_dict.get(current_date, 0)

        if count == 0:
            level = 0
        elif count <= 2:
            level = 1
        elif count <= 5:
            level = 2
        elif count <= 10:
            level = 3
        else:
            level = 4

        heatmap_data.append({
            'date': current_date,
            'count': count,
            'level': level
        })

    profile_user.email = profile_user.email[0] + profile_user.email[1] + profile_user.email[2] + "*****************"

    context = {
        'profile_user': profile_user,
        'total_submissions': total_submissions,
        'accepted_submissions': accepted_submissions,
        'problems_solved': problems_solved,
        'acceptance_rate': acceptance_rate,
        'recent_submissions': recent_submissions,
        'created_problems': created_problems,
        'achievements': achievements,
        'heatmap_data': heatmap_data
    }

    return render(request, 'main/profile.html', context)


@login_required
def submissions(request):
    # Get all submissions
    submissions_list = Submission.objects.all().order_by('-submitted_at')

    # Check if user wants to see all submissions or just their own
    show_all = request.GET.get('show_all', 'false').lower() == 'true'

    # By default, show only the current user's submissions
    if not show_all and not request.user.is_staff:
        submissions_list = submissions_list.filter(user=request.user)

    # Get filter parameters from GET request
    search_query = request.GET.get('search', '')
    problem_id = request.GET.get('problem_id', '')
    username = request.GET.get('user', '')
    verdict = request.GET.get('verdict', '')
    language = request.GET.get('language', '')

    # Apply filters
    if search_query:
        submissions_list = submissions_list.filter(problem__title__icontains=search_query)

    if problem_id:
        try:
            problem_id_int = int(problem_id)
            submissions_list = submissions_list.filter(problem__id=problem_id_int)
        except ValueError:
            pass

    if username:
        submissions_list = submissions_list.filter(user__username__icontains=username)

    if verdict:
        submissions_list = submissions_list.filter(verdict=verdict)

    if language:
        submissions_list = submissions_list.filter(language=language)

    return render(request, 'main/submissions.html', {
        'submissions': submissions_list,
        'show_all': show_all
    })

# --- УПРАВЛЕНИЕ КЛАССАМИ ---

@login_required
def my_organizations(request):
    # Классы, где пользователь - учитель
    owned_orgs = Organization.objects.filter(owner=request.user).annotate(members_count=Count('members'))
    # Классы, где пользователь - ученик
    joined_orgs = Organization.objects.filter(members__user=request.user).exclude(owner=request.user)

    return render(request, 'main/organizations.html', {
        'owned_orgs': owned_orgs,
        'joined_orgs': joined_orgs
    })


@login_required
def create_organization(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name:
            org = Organization.objects.create(name=name, owner=request.user)
            # Создатель автоматически становится участником
            OrganizationMember.objects.create(organization=org, user=request.user)
            messages.success(request, f'Класс "{name}" успешно создан!')
            return redirect('my_organizations')
        else:
            messages.error(request, 'Название класса не может быть пустым.')

    return render(request, 'main/create_organization.html')


@login_required
def join_organization(request):
    if request.method == 'POST':
        code = request.POST.get('invite_code', '').strip().upper()
        try:
            org = Organization.objects.get(invite_code=code)

            # Проверяем, не состоит ли уже
            if OrganizationMember.objects.filter(organization=org, user=request.user).exists():
                messages.info(request, f'Вы уже состоите в классе "{org.name}".')
            else:
                OrganizationMember.objects.create(organization=org, user=request.user)
                messages.success(request, f'Вы успешно вступили в класс "{org.name}"!')

            return redirect('my_organizations')
        except Organization.DoesNotExist:
            messages.error(request, 'Класс с таким кодом не найден. Проверьте код.')

    return render(request, 'main/join_organization.html')


@login_required
def org_dashboard(request, org_id):
    org = get_object_or_404(Organization, id=org_id)

    # Доступ только для владельца (учителя)
    if org.owner != request.user:
        messages.error(request, 'У вас нет прав для управления этим классом.')
        return redirect('my_organizations')

    # Собираем статистику по ученикам
    members = OrganizationMember.objects.filter(organization=org).select_related('user')
    students_data = []
    for member in members:
        # Считаем посылки только по задачам этого класса
        subs = Submission.objects.filter(user=member.user, problem__organization=org)
        solved = subs.filter(verdict='accepted').values('problem').distinct().count()

        students_data.append({
            'user': member.user,
            'total_subs': subs.count(),
            'solved': solved
        })

    return render(request, 'main/org_dashboard.html', {'org': org, 'students_data': students_data})


def vacancy_list(request):
    vacancies = Vacancy.objects.filter(is_active=True).order_by('-created_at')
    return render(request, 'main/vacancy_list.html', {'vacancies': vacancies})


@login_required
def vacancy_detail(request, vacancy_id):
    vacancy = get_object_or_404(Vacancy, id=vacancy_id)
    # Ищем заявку пользователя, если она есть
    application = JobApplication.objects.filter(vacancy=vacancy, applicant=request.user).first()

    can_apply = False
    test_completed = False

    if application:
        if application.test_started_at:
            # Проверяем, не истекло ли время
            deadline = application.test_started_at + timedelta(hours=vacancy.time_limit_hours)
            if timezone.now() < deadline:
                # Проверяем, решил ли он ВСЕ задачи из вакансии (и решил ли их после старта теста)
                required_problems = vacancy.problems.all()
                if required_problems.exists():
                    solved_count = Submission.objects.filter(
                        user=request.user,
                        problem__in=required_problems,
                        verdict='accepted',
                        submitted_at__gte=application.test_started_at  # Важно! Только после старта
                    ).values('problem').distinct().count()

                    if solved_count == required_problems.count():
                        test_completed = True
                        can_apply = True
                else:
                    # Если задач нет, можно откликаться сразу
                    can_apply = True

    context = {
        'vacancy': vacancy,
        'application': application,
        'can_apply': can_apply,
        'test_completed': test_completed
    }
    return render(request, 'main/vacancy_detail.html', context)


@login_required
def start_test(request, vacancy_id):
    vacancy = get_object_or_404(Vacancy, id=vacancy_id)
    application, created = JobApplication.objects.get_or_create(
        vacancy=vacancy, applicant=request.user
    )

    if not application.test_started_at:
        application.test_started_at = timezone.now()
        application.save()
        messages.info(request, f'Тест начат! У вас есть {vacancy.time_limit_hours} часов на решение задач.')

    return redirect('vacancy_detail', vacancy_id=vacancy.id)


@login_required
@require_verified
def my_vacancies(request):
    company = Company.objects.filter(owner=request.user).first()
    vacancies = Vacancy.objects.filter(company=company).order_by('-created_at') if company else []
    return render(request, 'main/my_vacancies.html', {'vacancies': vacancies})


# 2. Создание вакансии
@login_required
@require_verified
def create_vacancy(request):
    company = Company.objects.filter(owner=request.user).first()
    if not company:
        company = Company.objects.create(name=f"Компания {request.user.username}", owner=request.user)

    if request.method == 'POST':
        form = VacancyForm(request.POST)
        if form.is_valid():
            vacancy = form.save(commit=False)
            vacancy.company = company
            vacancy.save()
            form.save_m2m()
            messages.success(request, 'Вакансия успешно опубликована!')
            return redirect('my_vacancies')
    else:
        form = VacancyForm()

    return render(request, 'main/create_vacancy.html', {'form': form, 'title': 'Создать вакансию'})


# 3. Редактирование вакансии
@login_required
@require_verified
def edit_vacancy(request, vacancy_id):
    vacancy = get_object_or_404(Vacancy, id=vacancy_id)

    # Проверка безопасности: редактировать может только владелец
    if vacancy.company.owner != request.user:
        messages.error(request, 'У вас нет прав на редактирование этой вакансии.')
        return redirect('my_vacancies')

    if request.method == 'POST':
        form = VacancyForm(request.POST, instance=vacancy)
        if form.is_valid():
            form.save()
            messages.success(request, 'Вакансия успешно обновлена!')
            return redirect('my_vacancies')
    else:
        form = VacancyForm(instance=vacancy)

    return render(request, 'main/create_vacancy.html', {'form': form, 'title': 'Редактировать вакансию'})

@login_required
def submit_resume(request, vacancy_id):
    vacancy = get_object_or_404(Vacancy, id=vacancy_id)
    application = get_object_or_404(JobApplication, vacancy=vacancy, applicant=request.user)

    if request.method == 'POST':
        application.resume_text = request.POST.get('resume_text')
        if request.FILES.get('resume_file'):
            application.resume_file = request.FILES.get('resume_file')

        application.status = 'review'
        application.save()

        subject = f"🔥 Новый отклик на вакансию: {vacancy.title}"

        to_email = vacancy.company.owner.email if vacancy.company.owner.email else "codesportsupport@gmail.com"
        recipient_list = [to_email, "codesportsupport@gmail.com"]

        html_content = render_to_string('main/emails/new_application.html', {
            'application': application,
            'vacancy': vacancy,
            'applicant': request.user,
            'site_url': request.build_absolute_uri('/')[:-1]
        })

        msg = EmailMultiAlternatives(subject, "Пожалуйста, просмотрите это письмо в HTML-совместимом клиенте.",
                                     settings.DEFAULT_FROM_EMAIL, recipient_list)
        msg.attach_alternative(html_content, "text/html")

        if application.resume_file:
            msg.attach_file(application.resume_file.path)

        try:
            msg.send()
            messages.success(request, 'Ваше резюме успешно отправлено работодателю!')
        except Exception as e:
            messages.warning(request, 'Резюме сохранено, но не удалось отправить email-уведомление.')
            print(f"Ошибка отправки email: {e}")

        return redirect('vacancy_detail', vacancy_id=vacancy.id)

    return render(request, 'main/submit_resume.html', {'vacancy': vacancy})

@login_required
def logout(request):
    if request.method == 'POST':
        auth_logout(request)
        messages.success(request, 'You have been successfully logged out.')
        return redirect('login')
    
    return render(request, 'main/logout.html')