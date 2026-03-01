from django.contrib.auth.models import AbstractUser
from django.db import models
from phone_field import PhoneField

class User(AbstractUser):
    phone_number = PhoneField(blank=True, help_text='Contact phone number')
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    is_trader = models.BooleanField(default=False)
    
    # Wallet addresses
    usdt_wallet = models.CharField(max_length=255, blank=True)
    usdc_wallet = models.CharField(max_length=255, blank=True)
    
    # User role
    ROLE_CHOICES = [
        ('USER', 'Regular User'),
        ('PREMIUM', 'Premium User'),
        ('ANALYST', 'Signal Analyst'),
        ('ADMIN', 'Administrator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER')
    
    # Commission settings (for analysts)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Account status
    account_activated = models.BooleanField(default=True)
    activation_fee_paid = models.BooleanField(default=True)
    subscription_active = models.BooleanField(default=True)
    subscription_expiry = models.DateTimeField(null=True, blank=True)
    
    # Earnings
    total_earnings = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    available_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    admin_earnings = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    # Referral
    referral_code = models.CharField(max_length=20, unique=True, null=True, blank=True)
    referred_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)
    referral_commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    total_referral_earnings = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.username} - {self.email}"

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    
    # Social links
    twitter = models.URLField(blank=True)
    telegram = models.URLField(blank=True)
    discord = models.URLField(blank=True)
    
    # Statistics
    total_posts = models.IntegerField(default=0)
    total_views = models.IntegerField(default=0)
    total_likes_received = models.IntegerField(default=0)
    total_comments_received = models.IntegerField(default=0)
    
    # Payment info
    mpesa_phone = models.CharField(max_length=15, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=50, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"
 
    
class AccountActivation(models.Model):
    """Track account activation payments"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='activation')
    activation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=20, choices=[
        ('MPESA', 'M-Pesa'),
        ('PAYPAL', 'PayPal'),
        ('CRYPTO', 'Cryptocurrency'),
        ('BALANCE', 'Account Balance'),
    ], blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {'Activated' if self.paid else 'Pending'} - ${self.activation_fee}"
    
    class Meta:
        verbose_name = "Account Activation"
        verbose_name_plural = "Account Activations"