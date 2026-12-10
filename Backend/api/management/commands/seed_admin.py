import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed a permanent superuser/admin account from environment variables.'

    def handle(self, *args, **options):
        email = os.getenv('ADMIN_EMAIL', 'aika97032@gmail.com').strip().lower()
        password = os.getenv('ADMIN_PASSWORD', 'Aika97032@gmail.com').strip()
        name = os.getenv('ADMIN_NAME', 'AIKA').strip() or 'AIKA'

        if not password:
            self.stdout.write('ADMIN_PASSWORD not set; skipping admin seed.')
            return

        user = (
            User.objects.filter(email__iexact=email).first()
            or User.objects.filter(username__iexact=email).first()
        )
        if user:
            changed = False
            if not user.is_staff:
                user.is_staff = True
                changed = True
            if not user.is_superuser:
                user.is_superuser = True
                changed = True
            if changed:
                user.save()
                self.stdout.write(f'Updated existing user {email} to superuser.')
            else:
                self.stdout.write(f'Superuser {email} already exists.')
            return

        User.objects.create_superuser(
            username=email,
            email=email,
            password=password,
            first_name=name,
        )
        self.stdout.write(f'Created superuser {email}.')
