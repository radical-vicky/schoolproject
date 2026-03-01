from django.core.management.base import BaseCommand
from django.utils import timezone
from social.models import Post

class Command(BaseCommand):
    help = 'Check post eligibility for rewards'

    def handle(self, *args, **options):
        # Check posts that have reached 300 views
        eligible_posts = Post.objects.filter(
            is_reward_eligible=True,
            reward_paid=False,
            views__gte=300
        )
        
        for post in eligible_posts:
            self.stdout.write(
                f'Post {post.id} by {post.user.username} is eligible for ${post.earnings}'
            )