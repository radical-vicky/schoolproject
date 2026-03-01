from django.contrib import admin
from django.utils.html import format_html
from .models import Post, Comment, Follow, Notification, Tip

class PostAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'title_preview', 'post_type', 'views', 'likes_count', 'comments_count', 'is_featured', 'created_at')
    list_filter = ('post_type', 'is_published', 'is_featured', 'is_reward_eligible', 'reward_paid')
    search_fields = ('user__username', 'title', 'content')
    readonly_fields = ('views', 'shares', 'created_at', 'updated_at')
    list_editable = ('is_featured',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Author', {
            'fields': ('user', 'related_signal')
        }),
        ('Content', {
            'fields': ('post_type', 'title', 'content', 'image', 'video')
        }),
        ('Metrics', {
            'fields': ('views', 'shares', 'likes')
        }),
        ('Rewards', {
            'fields': ('is_reward_eligible', 'reward_paid', 'reward_amount')
        }),
        ('Status', {
            'fields': ('is_published', 'is_featured', 'created_at', 'updated_at')
        }),
    )
    
    def title_preview(self, obj):
        return obj.title[:50] + '...' if len(obj.title) > 50 else obj.title
    title_preview.short_description = 'Title'
    
    def likes_count(self, obj):
        return obj.total_likes
    likes_count.short_description = 'Likes'
    
    def comments_count(self, obj):
        return obj.total_comments
    comments_count.short_description = 'Comments'

class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'post', 'content_preview', 'total_likes', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'content')
    readonly_fields = ('created_at', 'updated_at')
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Comment'
    
    def total_likes(self, obj):
        return obj.total_likes
    total_likes.short_description = 'Likes'

class FollowAdmin(admin.ModelAdmin):
    list_display = ('follower', 'following', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('follower__username', 'following__username')
    date_hierarchy = 'created_at'

class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'actor', 'message_preview', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'actor__username', 'message')
    list_editable = ('is_read',)
    date_hierarchy = 'created_at'
    
    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'

class TipAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'amount', 'currency', 'post_link', 'created_at')
    list_filter = ('currency', 'created_at')
    search_fields = ('sender__username', 'receiver__username')
    date_hierarchy = 'created_at'
    
    def post_link(self, obj):
        if obj.post:
            return format_html('<a href="{}">View Post</a>', obj.post.id)
        return '-'
    post_link.short_description = 'Post'

admin.site.register(Post, PostAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(Follow, FollowAdmin)
admin.site.register(Notification, NotificationAdmin)
admin.site.register(Tip, TipAdmin)