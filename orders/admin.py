from django.contrib import admin
from .models import Category, Menu, Order, OrderItem, Payment

admin.site.register(Category)
admin.site.register(Menu)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Payment)

