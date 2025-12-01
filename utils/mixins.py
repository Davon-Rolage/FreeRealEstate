from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404
from django.contrib import messages


class AgentRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user is an agent"""
    
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_agent
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, "You need to be an agent to access this page.")
        raise PermissionDenied


class SuperuserRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user is a superuser"""
    
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_superuser
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, "You need to be an administrator to access this page.")
        raise PermissionDenied


class OwnerRequiredMixin(LoginRequiredMixin):
    """Mixin to ensure user owns the object"""
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.user != self.request.user and not self.request.user.is_superuser:
            messages.error(self.request, "You don't have permission to edit this item.")
            raise PermissionDenied
        return obj


class AjaxFormMixin:
    """Mixin to handle AJAX form submissions"""
    
    def form_valid(self, form):
        response = super().form_valid(form)
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return self.json_response({'success': True, 'redirect': self.get_success_url()})
        return response
    
    def form_invalid(self, form):
        response = super().form_invalid(form)
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return self.json_response({'success': False, 'errors': form.errors})
        return response
    
    def json_response(self, data):
        import json
        from django.http import JsonResponse
        return JsonResponse(data)


class PaginationMixin:
    """Mixin to handle pagination"""
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if hasattr(context, 'page_obj'):
            context['is_paginated'] = context['page_obj'].has_other_pages()
        return context


class FilterMixin:
    """Mixin to handle filtering"""
    
    def get_queryset(self):
        queryset = super().get_queryset()
        filters = self.get_filters()
        return queryset.filter(**filters)
    
    def get_filters(self):
        """Override this method to define filters"""
        return {}


class SearchMixin:
    """Mixin to handle search functionality"""
    
    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.GET.get('search', '').strip()
        
        if search_query:
            queryset = self.search_queryset(queryset, search_query)
        
        return queryset
    
    def search_queryset(self, queryset, search_query):
        """Override this method to define search logic"""
        return queryset


class OrderingMixin:
    """Mixin to handle ordering"""
    
    def get_queryset(self):
        queryset = super().get_queryset()
        ordering = self.get_ordering()
        
        if ordering:
            queryset = queryset.order_by(ordering)
        
        return queryset
    
    def get_ordering(self):
        """Override this method to define ordering logic"""
        return self.request.GET.get('ordering', '-created_at')


class ActivityLogMixin:
    """Mixin to log user activities"""
    
    def form_valid(self, form):
        response = super().form_valid(form)
        self.log_activity()
        return response
    
    def log_activity(self):
        """Override this method to define activity logging"""
        pass


class CacheMixin:
    """Mixin to handle caching"""
    
    cache_timeout = 300  # 5 minutes
    
    def get_cache_key(self):
        """Generate a unique cache key"""
        return f"{self.__class__.__name__}_{self.request.user.id}_{self.request.GET.urlencode()}"
    
    def dispatch(self, request, *args, **kwargs):
        cache_key = self.get_cache_key()
        
        from django.core.cache import cache
        cached_response = cache.get(cache_key)
        
        if cached_response is not None:
            return cached_response
        
        response = super().dispatch(request, *args, **kwargs)
        cache.set(cache_key, response, self.cache_timeout)
        
        return response


class SoftDeleteMixin:
    """Mixin to handle soft delete functionality"""
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        success_url = self.get_success_url()
        
        # Mark as deleted instead of actually deleting
        if hasattr(self.object, 'is_deleted'):
            self.object.is_deleted = True
            self.object.save()
        else:
            self.object.delete()
        
        messages.success(request, "Item deleted successfully.")
        return super().delete(request, *args, **kwargs)
