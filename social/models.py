from django.db import models
from django.conf import settings
from django.utils import timezone

class Post(models.Model):
    POST_TYPES = [
        ('SIGNAL', 'Trading Signal'),
        ('ANALYSIS', 'Market Analysis'),
        ('EDUCATION', 'Educational'),
        ('NEWS', 'Crypto News'),
        ('GENERAL', 'General Post'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='posts')
    post_type = models.CharField(max_length=20, choices=POST_TYPES, default='GENERAL')
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    # Media
    image = models.ImageField(upload_to='posts/', null=True, blank=True)
    video = models.FileField(upload_to='posts/videos/', null=True, blank=True)
    
    # For signal posts
    related_signal = models.ForeignKey('signals.TradingSignal', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Metrics
    views = models.IntegerField(default=0)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_posts', blank=True)
    shares = models.IntegerField(default=0)
    
    # For reward eligibility
    is_reward_eligible = models.BooleanField(default=True)
    reward_paid = models.BooleanField(default=False)
    reward_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    # Status
    is_published = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['post_type', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username}'s post: {self.title[:50]}"
    
    @property
    def total_likes(self):
        return self.likes.count()
    
    @property
    def total_comments(self):
        return self.comments.count()
    
    def calculate_earnings(self):
        """Calculate earnings based on views, likes, and comments"""
        if self.is_reward_eligible and self.views >= 300:
            # $5 per 1000 views
            base_reward = (self.views / 1000) * 5
            
            # Bonuses
            like_bonus = self.total_likes * 0.10  # $0.10 per like
            comment_bonus = self.total_comments * 0.20  # $0.20 per comment
            
            # Signal posts earn more
            if self.post_type == 'SIGNAL':
                base_reward *= 1.5  # 50% bonus for signal posts
            
            # Featured posts earn more
            if self.is_featured:
                base_reward *= 1.2  # 20% bonus for featured posts
            
            total = base_reward + like_bonus + comment_bonus
            return min(total, 100)  # Max $100 per post
        return 0
    
    @property
    def earnings(self):
        """Property that returns calculated earnings"""
        return self.calculate_earnings()
    
    def process_reward(self):
        """Process the reward and add to user's balance"""
        if not self.reward_paid and self.is_reward_eligible and self.views >= 300:
            amount = self.calculate_earnings()
            if amount > 0:
                # Update user balance
                self.user.total_earnings += amount
                self.user.available_balance += amount
                self.user.save()
                
                # Mark as paid
                self.reward_amount = amount
                self.reward_paid = True
                self.save()
                
                # Create transaction record with earning_category='POST'
                from payments.models import Transaction
                Transaction.objects.create(
                    user=self.user,
                    transaction_type='EARNING',
                    earning_category='POST',  # Set the category
                    amount=amount,
                    currency='USDT',
                    status='COMPLETED',
                    description=f'Earnings from post: {self.title[:50]}',
                    related_post=self,  # Link to the post
                    metadata={
                        'post_id': self.id,
                        'post_title': self.title,
                        'views': self.views,
                        'likes': self.total_likes,
                        'comments': self.total_comments
                    }
                )
                return True
        return False

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    content = models.TextField()
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_comments', blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.post}"
    
    @property
    def total_likes(self):
        return self.likes.count()

class Follow(models.Model):
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']
    
    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('LIKE', 'Like'),
        ('COMMENT', 'Comment'),
        ('FOLLOW', 'Follow'),
        ('MENTION', 'Mention'),
        ('REWARD', 'Reward'),
        ('SIGNAL', 'New Signal'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, null=True, blank=True)
    
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.notification_type}"

class Tip(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tips_sent')
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tips_received')
    post = models.ForeignKey('Post', on_delete=models.SET_NULL, null=True, blank=True)
    comment = models.ForeignKey('Comment', on_delete=models.SET_NULL, null=True, blank=True)
    
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=10, default='USDT')
    message = models.CharField(max_length=255, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.sender.username} tipped {self.receiver.username} ${self.amount}"