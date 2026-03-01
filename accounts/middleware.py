from django.shortcuts import redirect
from django.urls import reverse

class ActivationMiddleware:
    """Middleware to check if user account is activated"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # List of URLs that don't require activation
        exempt_urls = [
            reverse('accounts:activation_required'),
            reverse('accounts:activate_account'),
            reverse('accounts:activation_success'),
            reverse('accounts:activation_cancel'),
            reverse('account_logout'),
            reverse('account_login'),
            reverse('account_signup'),
            '/admin/',
        ]
        
        # Check if user is authenticated and not activated
        if request.user.is_authenticated:
            # Skip check for exempt URLs
            if request.path not in exempt_urls and not any(request.path.startswith(url) for url in exempt_urls):
                if not request.user.account_activated:
                    return redirect('accounts:activation_required')
        
        response = self.get_response(request)
        return response