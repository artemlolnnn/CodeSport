from django.db import migrations

ADMIN_GROUP = 'CodeSport Admins'


def grant_existing_admin(apps, schema_editor):
    """Переносит доступ к панели с имени пользователя на группу.

    Старый код считал администратором пользователя с ником
    CodeSupportOfficial; здесь этот аккаунт (если он есть) один раз
    добавляется в служебную группу, чтобы доступ не потерялся.
    """
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model('auth', 'User')

    group, _ = Group.objects.get_or_create(name=ADMIN_GROUP)
    user = User.objects.filter(username__iexact='CodeSupportOfficial').first()
    if user is None:
        return

    user.groups.add(group)
    if not user.is_staff:
        user.is_staff = True
        user.save(update_fields=['is_staff'])


def revoke(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.filter(name=ADMIN_GROUP).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('LearnApp', '0004_alter_submission_verdict'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(grant_existing_admin, revoke),
    ]
