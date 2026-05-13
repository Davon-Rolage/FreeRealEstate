from django.contrib.auth import authenticate
from rest_framework import serializers

from .models import User


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email_or_username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        email_or_username = attrs.get('email_or_username')
        password = attrs.get('password')
        
        if email_or_username and password:
            # Try to authenticate with email or username
            user = authenticate(
                request=self.context.get('request'),
                username=email_or_username,
                password=password
            )
            
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include email/username and password')


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile data"""
    profile_picture = serializers.ImageField(source='profile.profile_picture', read_only=True)
    bio = serializers.CharField(source='profile.bio', read_only=True)
    phone = serializers.CharField(source='profile.phone', read_only=True)
    location = serializers.CharField(source='profile.location', read_only=True)
    date_joined = serializers.DateTimeField(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 
                 'is_agent', 'is_staff', 'is_superuser', 'date_joined',
                 'phone_number', 'profile_picture', 'bio', 'phone', 'location']
        read_only_fields = ['id', 'email', 'is_agent', 'date_joined']


class UserStatsSerializer(serializers.Serializer):
    """Serializer for user statistics"""
    properties_count = serializers.IntegerField()
    favorites_count = serializers.IntegerField()
    is_agent = serializers.BooleanField()


class RegisterSerializer(serializers.Serializer):
    """Serializer for user registration via mobile API"""
    email = serializers.EmailField()
    password1 = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    def validate_email(self, value):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if User.objects.filter(email__iexact=value.strip()).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value.strip().lower()

    def validate(self, attrs):
        if attrs['password1'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Passwords do not match.'})
        return attrs