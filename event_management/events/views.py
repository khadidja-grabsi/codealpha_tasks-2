from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.db.models import Q
from .models import Event, Registration
from django.contrib.auth.models import User
from datetime import datetime

# Home page - List all events
def event_list(request):
    events = Event.objects.all().order_by('date')
    search_query = request.GET.get('search', '')
    
    if search_query:
        events = events.filter(
            Q(title__icontains=search_query) | 
            Q(location__icontains=search_query)
        )
    
    return render(request, 'events/event_list.html', {
        'events': events,
        'search_query': search_query
    })

# Event detail page
def event_detail(request, pk):
    event = get_object_or_404(Event, pk=pk)
    is_registered = False
    registration = None
    
    if request.user.is_authenticated:
        registration = Registration.objects.filter(
            user=request.user, 
            event=event
        ).first()
        is_registered = registration is not None and registration.status == 'confirmed'
    
    return render(request, 'events/event_detail.html', {
        'event': event,
        'is_registered': is_registered,
        'registration': registration
    })

# Register for an event
@login_required
def register_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    
    # Check if user already registered
    if Registration.objects.filter(user=request.user, event=event).exists():
        messages.warning(request, 'You are already registered for this event!')
        return redirect('event_detail', pk=pk)
    
    # Check if event is full
    if event.available_spots <= 0:
        messages.error(request, 'Sorry, this event is fully booked!')
        return redirect('event_detail', pk=pk)
    
    # Create registration
    Registration.objects.create(
        user=request.user,
        event=event,
        status='confirmed'
    )
    
    messages.success(request, f'Successfully registered for {event.title}!')
    return redirect('event_detail', pk=pk)

# Cancel registration
@login_required
def cancel_registration(request, pk):
    event = get_object_or_404(Event, pk=pk)
    registration = get_object_or_404(
        Registration, 
        user=request.user, 
        event=event,
        status='confirmed'
    )
    
    registration.status = 'cancelled'
    registration.save()
    
    messages.success(request, f'Your registration for {event.title} has been cancelled.')
    return redirect('my_registrations')

# My registrations
@login_required
def my_registrations(request):
    registrations = Registration.objects.filter(
        user=request.user,
        status='confirmed'
    ).select_related('event').order_by('event__date')
    
    return render(request, 'events/my_registrations.html', {
        'registrations': registrations
    })

# Authentication Views
def register_user(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        
        if password != password2:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'events/register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return render(request, 'events/register.html')
        
        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        messages.success(request, 'Registration successful!')
        return redirect('event_list')
    
    return render(request, 'events/register.html')

def login_user(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'Login successful!')
            return redirect('event_list')
        else:
            messages.error(request, 'Invalid username or password!')
    
    return render(request, 'events/login.html')

def logout_user(request):
    # Using Django's built-in logout
    pass