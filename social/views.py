from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Post, Comment, Follow, Notification, Tip
from .forms import PostForm, CommentForm, TipForm, PostSearchForm
import json

# Get the User model
User = get_user_model()

def post_list(request):
    posts = Post.objects.filter(is_published=True).select_related('user').prefetch_related('likes', 'comments')
    
    # Search/filter
    search_form = PostSearchForm(request.GET)
    if search_form.is_valid():
        query = search_form.cleaned_data.get('query')
        post_type = search_form.cleaned_data.get('post_type')
        sort_by = search_form.cleaned_data.get('sort_by')
        
        if query:
            posts = posts.filter(Q(title__icontains=query) | Q(content__icontains=query))
        
        if post_type:
            posts = posts.filter(post_type=post_type)
        
        if sort_by:
            if sort_by == '-likes':
                posts = posts.annotate(likes_count=Count('likes')).order_by('-likes_count')
            else:
                posts = posts.order_by(sort_by)
    
    # Pagination
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
    }
    return render(request, 'social/post_list.html', context)

def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related('user').prefetch_related(
        'comments__user', 'comments__replies__user', 'likes'
    ), id=post_id, is_published=True)
    
    # Increment view count
    post.views += 1
    post.save(update_fields=['views'])
    
    # Check if user liked this post
    user_liked = False
    if request.user.is_authenticated:
        user_liked = request.user in post.likes.all()
    
    # Comments
    comments = post.comments.filter(parent=None).select_related('user').prefetch_related('replies__user', 'replies__likes', 'likes')
    comment_form = CommentForm()
    tip_form = TipForm()
    
    context = {
        'post': post,
        'user_liked': user_liked,
        'comments': comments,
        'comment_form': comment_form,
        'tip_form': tip_form,
    }
    return render(request, 'social/post_detail.html', context)

@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()
            messages.success(request, 'Post created successfully!')
            return redirect('social:post_detail', post_id=post.id)
    else:
        form = PostForm()
    
    return render(request, 'social/create_post.html', {'form': form})

@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Post updated successfully!')
            return redirect('social:post_detail', post_id=post.id)
    else:
        form = PostForm(instance=post)
    
    return render(request, 'social/edit_post.html', {'form': form, 'post': post})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Post deleted successfully!')
        return redirect('social:post_list')
    
    return render(request, 'social/delete_post.html', {'post': post})

@login_required
def like_post(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)
        
        if request.user in post.likes.all():
            post.likes.remove(request.user)
            liked = False
        else:
            post.likes.add(request.user)
            liked = True
            
            # Create notification
            if request.user != post.user:
                Notification.objects.create(
                    user=post.user,
                    notification_type='LIKE',
                    actor=request.user,
                    post=post,
                    message=f"{request.user.username} liked your post"
                )
        
        return JsonResponse({
            'success': True,
            'liked': liked,
            'total_likes': post.likes.count()
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    if request.method == 'POST':
        content = request.POST.get('content')
        parent_id = request.POST.get('parent_id')
        
        if not content:
            messages.error(request, 'Comment cannot be empty.')
            return redirect('social:post_detail', post_id=post.id)
        
        comment = Comment.objects.create(
            post=post,
            user=request.user,
            content=content
        )
        
        if parent_id:
            try:
                parent = Comment.objects.get(id=parent_id)
                comment.parent = parent
                comment.save()
            except Comment.DoesNotExist:
                pass
        
        # Create notification
        if request.user != post.user and not parent_id:
            Notification.objects.create(
                user=post.user,
                notification_type='COMMENT',
                actor=request.user,
                post=post,
                message=f"{request.user.username} commented on your post"
            )
        
        # Create notification for parent comment owner if it's a reply
        if parent_id and comment.parent and request.user != comment.parent.user:
            Notification.objects.create(
                user=comment.parent.user,
                notification_type='COMMENT',
                actor=request.user,
                post=post,
                comment=comment,
                message=f"{request.user.username} replied to your comment"
            )
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'comment': {
                    'id': comment.id,
                    'user': comment.user.username,
                    'user_profile_pic': comment.user.profile.profile_picture.url if hasattr(comment.user, 'profile') and comment.user.profile.profile_picture else None,
                    'content': comment.content,
                    'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
                    'total_likes': 0,
                    'parent_id': comment.parent.id if comment.parent else None,
                }
            })
        
        messages.success(request, 'Comment added successfully!')
        return redirect('social:post_detail', post_id=post.id)
    
    return redirect('social:post_detail', post_id=post.id)

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    post_id = comment.post.id
    
    if request.method == 'POST':
        comment.delete()
        messages.success(request, 'Comment deleted successfully!')
        return redirect('social:post_detail', post_id=post_id)
    
    return render(request, 'social/delete_comment.html', {'comment': comment})

@login_required
def like_comment(request, comment_id):
    if request.method == 'POST':
        comment = get_object_or_404(Comment, id=comment_id)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            liked = False
        else:
            comment.likes.add(request.user)
            liked = True
            
            # Create notification
            if request.user != comment.user:
                Notification.objects.create(
                    user=comment.user,
                    notification_type='LIKE',
                    actor=request.user,
                    comment=comment,
                    message=f"{request.user.username} liked your comment"
                )
        
        return JsonResponse({
            'success': True,
            'liked': liked,
            'total_likes': comment.likes.count()
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})

@login_required
def follow_user(request, username):
    user_to_follow = get_object_or_404(User, username=username)
    
    if request.user == user_to_follow:
        return JsonResponse({'success': False, 'error': 'Cannot follow yourself'})
    
    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=user_to_follow
    )
    
    if created:
        # Create notification
        Notification.objects.create(
            user=user_to_follow,
            notification_type='FOLLOW',
            actor=request.user,
            message=f"{request.user.username} started following you"
        )
        
        return JsonResponse({'success': True, 'following': True})
    else:
        follow.delete()
        return JsonResponse({'success': True, 'following': False})

@login_required
def notifications(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    
    # Mark as read
    unread = notifications.filter(is_read=False)
    unread.update(is_read=True)
    
    paginator = Paginator(notifications, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'social/notifications.html', {'page_obj': page_obj})

@login_required
def tip_user(request, user_id):  # Changed from username to user_id
    """
    View to handle tipping a user by ID
    """
    receiver = get_object_or_404(User, id=user_id)  # Look up by ID
    
    if request.method == 'POST':
        # Get form data
        amount = request.POST.get('amount')
        message = request.POST.get('message', '')
        
        # Validate amount
        try:
            amount = float(amount)
            if amount <= 0:
                messages.error(request, 'Amount must be greater than 0.')
                return redirect(request.META.get('HTTP_REFERER', 'social:post_list'))
        except (TypeError, ValueError):
            messages.error(request, 'Invalid amount.')
            return redirect(request.META.get('HTTP_REFERER', 'social:post_list'))
        
        # Check if user is trying to tip themselves
        if request.user == receiver:
            messages.error(request, 'You cannot tip yourself.')
            return redirect(request.META.get('HTTP_REFERER', 'social:post_list'))
        
        # Check if user has enough balance
        if request.user.available_balance < amount:
            messages.error(request, f'Insufficient balance. You have ${request.user.available_balance:.2f} available.')
            return redirect(request.META.get('HTTP_REFERER', 'social:post_list'))
        
        # Create tip record
        tip = Tip.objects.create(
            sender=request.user,
            receiver=receiver,
            amount=amount,
            message=message,
            currency='USDT'
        )
        
        # Update balances
        request.user.available_balance -= amount
        request.user.save()
        
        receiver.total_earnings += amount
        receiver.available_balance += amount
        receiver.save()
        
        # Create notification
        Notification.objects.create(
            user=receiver,
            notification_type='TIP',
            actor=request.user,
            message=f"{request.user.username} tipped you ${amount} USDT"
        )
        
        messages.success(request, f'Successfully tipped ${amount} to {receiver.username}!')
        
        # Redirect back to the referring page
        return redirect(request.META.get('HTTP_REFERER', 'social:post_list'))
    
    # GET request - show tip form
    form = TipForm()
    return render(request, 'social/tip.html', {
        'form': form,
        'receiver': receiver
    })

@login_required
def my_posts(request):
    posts = Post.objects.filter(user=request.user).order_by('-created_at')
    
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'is_my_posts': True,
    }
    return render(request, 'social/my_posts.html', context)

@login_required
def feed(request):
    # Get posts from followed users
    following = Follow.objects.filter(follower=request.user).values_list('following', flat=True)
    posts = Post.objects.filter(
        Q(user__in=following) | Q(user=request.user),
        is_published=True
    ).select_related('user').prefetch_related('likes', 'comments').order_by('-created_at')
    
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'is_feed': True,
    }
    return render(request, 'social/feed.html', context)

@csrf_exempt
def get_trending_posts(request):
    # Get posts with most engagement in last 24h
    last_24h = timezone.now() - timezone.timedelta(hours=24)
    posts = Post.objects.filter(
        created_at__gte=last_24h,
        is_published=True
    ).annotate(
        engagement=Count('likes') + Count('comments') + Count('views')
    ).order_by('-engagement')[:10]
    
    data = []
    for post in posts:
        data.append({
            'id': post.id,
            'title': post.title,
            'user': post.user.username,
            'views': post.views,
            'likes': post.total_likes,
            'comments': post.total_comments,
            'created_at': post.created_at.strftime('%Y-%m-%d %H:%M'),
        })
    
    return JsonResponse({'success': True, 'posts': data})