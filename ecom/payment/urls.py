
from django.urls import path,include
from .import views

urlpatterns = [
    path('payment_success',views.payment_success,name='payment_success'),
    path('checkout',views.checkout,name='checkout'),
    path('billing_info',views.billing_info,name="billing_info"),
    path('process_order',views.process_order,name="process_order"),
    path('billing_info/<int:id>/', views.billing_info, name="billing_info"),
    path('payment_success/<str:uid>/', views.payment_success, name='payment_success'),
    path('payment_failure/<str:uid>/', views.payment_failure, name='payment_failure'),

    
]