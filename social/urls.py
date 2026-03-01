from django.urls import path
from . import views

app_name = 'social'

urlpatterns = [
    path('', views.post_list, name='post_list'),
    path('feed/', views.feed, name='feed'),
    path('my-posts/', views.my_posts, name='my_posts'),
    path('create/', views.create_post, name='create_post'),
    path('<int:post_id>/', views.post_detail, name='post_detail'),
    path('<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('<int:post_id>/delete/', views.delete_post, name='delete_post'),
    path('<int:post_id>/like/', views.like_post, name='like_post'),
    path('<int:post_id>/comment/', views.add_comment, name='add_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('comment/<int:comment_id>/like/', views.like_comment, name='like_comment'),
    path('follow/<str:username>/', views.follow_user, name='follow_user'),
    path('tip/<int:user_id>/', views.tip_user, name='tip_user'),  # Changed to accept ID
    path('notifications/', views.notifications, name='notifications'),
    path('api/trending/', views.get_trending_posts, name='api_trending'),
]