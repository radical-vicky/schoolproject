from django.db import models

class SiteBackground(models.Model):
    BACKGROUND_TYPES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('color', 'Color'),
    ]
    
    name = models.CharField(max_length=100, default='Default Background')
    background_type = models.CharField(max_length=10, choices=BACKGROUND_TYPES, default='color')
    
    # For image
    image = models.ImageField(upload_to='backgrounds/', null=True, blank=True)
    
    # For video
    video = models.FileField(upload_to='backgrounds/videos/', null=True, blank=True)
    
    # For color/gradient
    color = models.CharField(max_length=200, default='linear-gradient(135deg, #FFA500 0%, #FF4500 100%)')
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Site Background'
        verbose_name_plural = 'Site Backgrounds'

class SiteSettings(models.Model):
    """General site settings"""
    site_name = models.CharField(max_length=100, default='VJCryptoSystem')
    site_description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='site/', null=True, blank=True)
    favicon = models.ImageField(upload_to='site/', null=True, blank=True)
    
    # Contact information
    contact_email = models.EmailField(blank=True)
    support_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    
    # Social links
    twitter_url = models.URLField(blank=True)
    telegram_url = models.URLField(blank=True)
    discord_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    
    # SEO settings
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    meta_keywords = models.CharField(max_length=500, blank=True)
    
    # Analytics
    google_analytics_id = models.CharField(max_length=50, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.site_name
    
    class Meta:
        verbose_name = 'Site Setting'
        verbose_name_plural = 'Site Settings'