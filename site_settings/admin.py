from django.contrib import admin
from .models import SiteBackground, SiteSettings

class SiteBackgroundAdmin(admin.ModelAdmin):
    list_display = ('name', 'background_type', 'is_active', 'created_at')
    list_filter = ('background_type', 'is_active')
    search_fields = ('name',)
    list_editable = ('is_active',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'background_type', 'is_active')
        }),
        ('Media', {
            'fields': ('image', 'video'),
            'description': 'Upload image or video for background'
        }),
        ('Color Settings', {
            'fields': ('color',),
            'description': 'Use CSS color or gradient (e.g., linear-gradient(135deg, #FFA500 0%, #FF4500 100%))'
        }),
    )

class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('site_name', 'contact_email', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('site_name', 'contact_email')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('site_name', 'site_description', 'logo', 'favicon', 'is_active')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'support_email', 'phone')
        }),
        ('Social Links', {
            'fields': ('twitter_url', 'telegram_url', 'discord_url', 'github_url')
        }),
        ('SEO Settings', {
            'fields': ('meta_title', 'meta_description', 'meta_keywords')
        }),
        ('Analytics', {
            'fields': ('google_analytics_id',)
        }),
    )

admin.site.register(SiteBackground, SiteBackgroundAdmin)
admin.site.register(SiteSettings, SiteSettingsAdmin)