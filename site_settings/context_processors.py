from .models import SiteBackground, SiteSettings

def site_settings(request):
    """
    Context processor to add site settings to all templates
    """
    context = {}
    
    # Get active background
    try:
        background = SiteBackground.objects.filter(is_active=True).first()
        if background:
            if background.background_type == 'video' and background.video:
                context['background_video'] = background.video
            elif background.background_type == 'image' and background.image:
                context['background_image'] = background.image
            elif background.background_type == 'color' and background.color:
                context['background_color'] = background.color
            else:
                context['background_color'] = 'linear-gradient(135deg, #0a0c0f 0%, #1a1e24 100%)'
        else:
            context['background_color'] = 'linear-gradient(135deg, #0a0c0f 0%, #1a1e24 100%)'
    except Exception as e:
        print(f"Background error: {e}")
        context['background_color'] = 'linear-gradient(135deg, #0a0c0f 0%, #1a1e24 100%)'
    
    # Get site settings
    try:
        settings = SiteSettings.objects.filter(is_active=True).first()
        if settings:
            context.update({
                'site_name': settings.site_name,
                'site_description': settings.site_description,
                'site_logo': settings.logo,
                'site_favicon': settings.favicon,
                'contact_email': settings.contact_email,
                'support_email': settings.support_email,
                'phone': settings.phone,
                'twitter_url': settings.twitter_url,
                'telegram_url': settings.telegram_url,
                'discord_url': settings.discord_url,
                'github_url': settings.github_url,
            })
        else:
            context['site_name'] = 'VJCryptoSystem'
    except Exception as e:
        print(f"Site settings error: {e}")
        context['site_name'] = 'VJCryptoSystem'
    
    return context