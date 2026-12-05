from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ('Выдаёт или забирает доступ к панели управления CodeSport '
            '(группа из settings.CODESPORT_ADMIN_GROUP).')

    def add_arguments(self, parser):
        parser.add_argument('username', help='Имя пользователя.')
        parser.add_argument('--revoke', action='store_true',
                            help='Забрать доступ вместо выдачи.')

    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']

        try:
            user = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            raise CommandError(f'Пользователь {username!r} не найден.')

        group, _ = Group.objects.get_or_create(
            name=settings.CODESPORT_ADMIN_GROUP)

        if options['revoke']:
            user.groups.remove(group)
            self.stdout.write(self.style.WARNING(
                f'Доступ к панели забран у {user.username}.'))
            return

        user.groups.add(group)
        if not user.is_staff:
            user.is_staff = True
            user.save(update_fields=['is_staff'])
        self.stdout.write(self.style.SUCCESS(
            f'Доступ к панели выдан {user.username}.'))
