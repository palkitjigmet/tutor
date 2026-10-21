from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from .models import TutorProfile
from .forms import TutorProfileForm
from django.db.models import Q, Avg, Count
from reviews.models import Review

class TutorListView(ListView):
    model = TutorProfile
    template_name = 'tutors/list.html'
    context_object_name = 'tutors'

    def get_queryset(self):
        queryset = super().get_queryset().annotate(
            avg_rating=Avg('user__reviews_received__rating'),
            reviews_count=Count('user__reviews_received', distinct=True)
        )
        query = self.request.GET.get('q')
        location = self.request.GET.get('location')
        max_price = self.request.GET.get('max_price')

        if query:
            queryset = queryset.filter(
                Q(subject__icontains=query) | Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query)
            )
        if location:
            queryset = queryset.filter(location__icontains=location)
        if max_price and max_price.isdigit():
            queryset = queryset.filter(fees_per_hour__lte=max_price)

        return queryset

class TutorDetailView(DetailView):
    model = TutorProfile
    template_name = 'tutors/detail.html'
    context_object_name = 'tutor'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tutor = self.get_object()
        reviews = Review.objects.filter(reviewee=tutor.user).select_related('reviewer').order_by('-created_at')
        context['reviews'] = reviews
        context['reviews_count'] = reviews.count()
        if reviews.exists():
            context['average_rating'] = round(sum(r.rating for r in reviews) / reviews.count(), 1)
        else:
            context['average_rating'] = None
        return context

class TutorProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = TutorProfile
    form_class = TutorProfileForm
    template_name = 'tutors/profile_form.html'
    success_url = reverse_lazy('bookings:tutor_dashboard')

    def get_object(self, queryset=None):
        profile, created = TutorProfile.objects.get_or_create(user=self.request.user)
        return profile
