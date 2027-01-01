import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from api.models import UserRole, Garage
from django.shortcuts import render

@csrf_exempt
def register(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except:
        data = request.POST.dict()

    username = data.get('username', '')
    password = data.get('password', '')
    garage_name = data.get('garage_name', f"{username}'s Garage")

    if not username or not password:
        return JsonResponse({'error': 'Username and password required'}, status=400)
    if User.objects.filter(username=username).exists():
        return JsonResponse({'error': 'Username already exists. Please choose a different username or login.'}, status=400)
    if Garage.objects.filter(name=garage_name).exists():
        return JsonResponse({'error': 'A garage with this name already exists.'}, status=400)

    user = User.objects.create_user(username=username, password=password)
    garage = Garage.objects.create(name=garage_name, owner=user, phone=data.get('phone', ''))
    UserRole.objects.create(user=user, role='owner', garage=garage)
    refresh = RefreshToken.for_user(user)
    return JsonResponse({
        'message': 'Registration successful',
        'access': str(refresh.access_token),
        'garage_id': garage.id, 'garage_name': garage.name, 'role': 'owner'
    })

@csrf_exempt
def login(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except:
        data = request.POST.dict()

    user = authenticate(username=data.get('username',''), password=data.get('password',''))
    if user:
        refresh = RefreshToken.for_user(user)
        role_data = {}
        try:
            role = UserRole.objects.get(user=user)
            role_data = {'role': role.role, 'garage_id': role.garage.id if role.garage else None, 'garage_name': role.garage.name if role.garage else None}
        except UserRole.DoesNotExist:
            role_data = {'role': 'unassigned', 'garage_id': None, 'garage_name': None}
        return JsonResponse({'access': str(refresh.access_token), 'username': user.username, **role_data})
    return JsonResponse({'error': 'Invalid credentials'}, status=401)

def login_page(request):
    return render(request, 'login.html')

def register_page(request):
    return render(request, 'register.html')


import os
def google_login(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST.dict()

    id_token = data.get('id_token', '').strip()
    if not id_token:
        return JsonResponse({'error': 'id_token required'}, status=400)

    client_id = os.environ.get('GOOGLE_OAUTH_CLIENT_ID', '')
    try:
        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_requests
        info = google_id_token.verify_oauth2_token(id_token, google_requests.Request(), client_id)
    except Exception as e:
        return JsonResponse({'error': f'Invalid Google token: {e}'}, status=401)

    email = info.get('email', '')
    name = info.get('name', '') or email.split('@')[0]
    if not email:
        return JsonResponse({'error': 'Google token has no email'}, status=400)

    from django.contrib.auth.models import User
    from api.models import Garage, UserRole
    username = email.split('@')[0]
    user = User.objects.filter(email=email).first() or User.objects.filter(username=username).first()
    created = False
    if not user:
        user = User.objects.create_user(username=username, email=email)
        user.set_unusable_password()
        user.save()
        garage = Garage.objects.create(name=f"{name}'s Garage", owner=user)
        UserRole.objects.create(user=user, role='owner', garage=garage)
        created = True
    role = UserRole.objects.filter(user=user).first()
    refresh = RefreshToken.for_user(user)
    return JsonResponse({
        'access': str(refresh.access_token),
        'username': user.username,
        'role': role.role if role else 'owner',
        'garage_id': role.garage.id if role and role.garage else None,
        'garage_name': role.garage.name if role and role.garage else None,
        'created': created,
    })
