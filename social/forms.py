from django import forms
from .models import Post, Comment, Tip

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['post_type', 'title', 'content', 'image', 'video', 'related_signal']
        widgets = {
            'post_type': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter title'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': 'Write your post content here...'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'video': forms.FileInput(attrs={'class': 'form-control'}),
            'related_signal': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        post_type = cleaned_data.get('post_type')
        related_signal = cleaned_data.get('related_signal')
        
        if post_type == 'SIGNAL' and not related_signal:
            raise forms.ValidationError("Please select a related signal for signal posts")
        
        return cleaned_data

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Write your comment...'
            }),
        }
class TipForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=20,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': 'Enter amount'
        })
    )
    currency = forms.ChoiceField(
        choices=[('USDT', 'USDT'), ('USDC', 'USDC')],
        widget=forms.Select(attrs={'class': 'form-control'}),
        required=False
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Optional message...'
        })
    )

class PostSearchForm(forms.Form):
    query = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search posts...'}))
    post_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Post.POST_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    sort_by = forms.ChoiceField(
        choices=[
            ('-created_at', 'Latest'),
            ('-views', 'Most Viewed'),
            ('-likes', 'Most Liked'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )