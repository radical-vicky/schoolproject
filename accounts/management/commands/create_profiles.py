from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import UserProfile

User = get_user_model()

class Command(BaseCommand):
    help = 'Create missing user profiles'

    def handle(self, *args, **options):
        users_without_profile = []
        for user in User.objects.all():
            try:
                # Check if profile exists
                profile = user.profile
            except UserProfile.DoesNotExist:
                users_without_profile.append(user)
                # Create profile
                UserProfile.objects.create(user=user)
                self.stdout.write(self.style.SUCCESS(f'Created profile for user: {user.username}'))
        
        if users_without_profile:
            self.stdout.write(self.style.SUCCESS(f'Created {len(users_without_profile)} missing profiles'))
        else:
            self.stdout.write(self.style.SUCCESS('All users have profiles'))