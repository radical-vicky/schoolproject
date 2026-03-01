from django.core.management.base import BaseCommand
from django.utils import timezone
from social.models import Post

class Command(BaseCommand):
    help = 'Process rewards for eligible posts'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Process posts older than X days (default: 7)'
        )

    def handle(self, *args, **options):
        days = options['days']
        cutoff_date = timezone.now() - timezone.timedelta(days=days)
        
        # Get eligible posts that haven't been paid yet
        eligible_posts = Post.objects.filter(
            is_reward_eligible=True,
            reward_paid=False,
            views__gte=300,
            created_at__lte=cutoff_date
        )
        
        processed = 0
        total_amount = 0
        
        for post in eligible_posts:
            if post.process_reward():
                processed += 1
                total_amount += post.reward_amount
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Processed reward for post {post.id}: ${post.reward_amount} to {post.user.username}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Completed: Processed {processed} posts, total ${total_amount} distributed'
            )
        )