from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    
    # Customer pages
    path('menu/', views.menu_list, name='menu_list'),
    path('cart/', views.cart_view, name='cart'),
    path('add/<int:menu_id>/', views.add_to_cart, name='add_to_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('success/<int:order_id>/', views.order_success, name='order_success'),
    path('orders/', views.my_orders, name='my_orders'),
    
    # Custom Admin Dashboard (PANEL ADMIN CUSTOM)
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/report/', views.report, name='admin_report'),
    path('dashboard/menu/', views.admin_menu_list, name='admin_menu_list'),
    path('dashboard/menu/create/', views.admin_menu_create, name='admin_menu_create'),
    path('dashboard/menu/<int:menu_id>/edit/', views.admin_menu_update, name='admin_menu_update'),
    path('dashboard/menu/<int:menu_id>/delete/', views.admin_menu_delete, name='admin_menu_delete'),
    path('order/<int:order_id>/update/', views.update_order_status, name='update_order_status'),
    path('dashboard/order/<int:order_id>/', views.admin_order_detail, name='admin_order_detail'),
]