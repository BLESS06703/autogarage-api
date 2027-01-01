from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models import *
from api.views import get_user_garage

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):
    user = request.user
    garage = get_user_garage(user)
    
    if not garage and not user.is_superuser:
        return Response({'error': 'No garage assigned'}, status=403)
    
    customers = Customer.objects.filter(garage=garage) if garage else Customer.objects.all()
    vehicles = Vehicle.objects.filter(garage=garage) if garage else Vehicle.objects.all()
    work_orders = WorkOrder.objects.filter(garage=garage) if garage else WorkOrder.objects.all()
    payments = Payment.objects.filter(work_order__garage=garage) if garage else Payment.objects.all()
    inventory = InventoryItem.objects.filter(garage=garage) if garage else InventoryItem.objects.all()
    
    return Response({
        'total_customers': customers.count(),
        'total_vehicles': vehicles.count(),
        'active_jobs': work_orders.filter(status__in=['In Progress', 'Awaiting Parts', 'Ready (Pending Invoice)']).count(),
        'completed_today': work_orders.filter(status='Completed').count(),
        'total_revenue': sum(float(p.amount) for p in payments),
        'low_stock': inventory.filter(quantity__lt=models.F('min_threshold')).count(),
    })

from django.shortcuts import render

def dashboard_page(request):
    from django.http import HttpResponse
    html = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AutoGarage Pro – Diagnostic</title></head>
<body style="background:#0d0d0d;color:#fff;font-family:sans-serif;padding:24px">
  <h2 style="color:#ff6f00">Dashboard diagnostic page</h2>
  <p>If you can read this, the browser is not caching the old page.</p>
  <p>token: <span id="tok">…</span></p>
  <p>user: <span id="usr">…</span></p>
  <p>api: <span id="api">…</span></p>
  <button onclick="testApi()" style="padding:10px 16px;background:#ff6f00;color:#fff;border:none;border-radius:8px">Test /api/dashboard/</button>
  <pre id="out" style="margin-top:16px;color:#0f0;font-size:12px"></pre>
  <script>
    document.getElementById('tok').textContent = localStorage.getItem('token') ? 'present' : 'MISSING';
    try { document.getElementById('usr').textContent = localStorage.getItem('user') || 'MISSING'; } catch(e) {}
    document.getElementById('api').textContent = 'https://autogarage-api-wwj4.onrender.com/api';
    async function testApi(){
      var t = localStorage.getItem('token') || '';
      try {
        var r = await fetch('https://autogarage-api-wwj4.onrender.com/api/dashboard/', {
          headers: { 'Authorization': 'Bearer ' + t }
        });
        var txt = await r.text();
        document.getElementById('out').textContent = 'STATUS ' + r.status + '
' + txt;
      } catch(e) {
        document.getElementById('out').textContent = 'ERROR: ' + e.message;
      }
    }
  </script>
</body>
</html>"""
    resp = HttpResponse(html, content_type="text/html; charset=utf-8")
    resp["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp["Pragma"] = "no-cache"
    resp["Expires"] = "0"
    return resp


def offline_page(request):
    return render(request, 'offline.html')
