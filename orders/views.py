from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum, Count, Avg, F

from .forms import CheckoutForm, LoginForm, MenuForm, RegisterForm, UpdateOrderStatusForm
from .models import Category, Menu, Order, OrderItem, Payment


def is_admin(user):
    return user.is_superuser


def is_customer(user):
    return user.is_authenticated and not user.is_superuser


# ========== AUTHENTICATION ==========
def register_view(request):
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('menu_list')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.is_superuser = False
            user.is_staff = False
            user.save()
            
            login(request, user)
            messages.success(request, 'Register successful. Welcome!')
            return redirect('menu_list')
    else:
        form = RegisterForm()

    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('menu_list')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Login successful.')

            # redirect berdasarkan role
            if user.is_superuser:
                return redirect('admin_dashboard')
            else:
                return redirect('menu_list')
    else:
        form = LoginForm()

    return render(request, 'auth/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


# ========== CUSTOMER VIEWS ==========
@login_required
def menu_list(request):
    """Customer bisa lihat menu, admin JUGA bisa lihat sebagai preview"""
    categories = Category.objects.all()
    menus = Menu.objects.filter(is_available=True)

    category_id = request.GET.get('category')
    if category_id:
        menus = menus.filter(category_id=category_id)

    return render(request, 'menu_list.html', {
        'menus': menus,
        'categories': categories
    })


@login_required
def add_to_cart(request, menu_id):
    """HANYA customer yang bisa add to cart, admin TIDAK"""
    if request.user.is_superuser:
        messages.warning(request, 'Admin cannot add items to cart.')
        return redirect('menu_list')
    
    cart = request.session.get('cart', {})
    cart[str(menu_id)] = cart.get(str(menu_id), 0) + 1
    request.session['cart'] = cart
    messages.success(request, 'Added to cart.')
    return redirect('cart')


@login_required
def cart_view(request):
    """HANYA customer yang bisa lihat cart"""
    if request.user.is_superuser:
        messages.warning(request, 'Admin cannot view shopping cart.')
        return redirect('admin_dashboard')
    
    cart = request.session.get('cart', {})
    items = []
    total = 0

    for menu_id, qty in cart.items():
        menu = Menu.objects.get(id=menu_id)
        subtotal = menu.price * qty
        total += subtotal
        items.append({
            'menu': menu,
            'qty': qty,
            'subtotal': subtotal
        })

    return render(request, 'cart.html', {
        'items': items,
        'total': total
    })


@login_required
def checkout(request):
    """HANYA customer yang bisa checkout"""
    if request.user.is_superuser:
        messages.warning(request, 'Admin cannot checkout.')
        return redirect('admin_dashboard')
    
    cart = request.session.get('cart', {})
    if not cart:
        return redirect('menu_list')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = Order.objects.create(user=request.user)

            total = 0
            for menu_id, qty in cart.items():
                menu = Menu.objects.get(id=menu_id)
                OrderItem.objects.create(
                    order=order,
                    menu=menu,
                    quantity=qty,
                    price=menu.price
                )
                total += menu.price * qty

            order.total_price = total
            order.save()

            Payment.objects.create(
                order=order,
                method=form.cleaned_data['payment_method']
            )

            request.session['cart'] = {}
            messages.success(request, 'Order created successfully.')
            return redirect('order_success', order.id)
    else:
        form = CheckoutForm()

    return render(request, 'checkout.html', {'form': form})


@login_required
def order_success(request, order_id):
    """HANYA customer yang bisa lihat order success"""
    if request.user.is_superuser:
        messages.warning(request, 'Admin cannot view customer order success.')
        return redirect('admin_dashboard')
    
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'order_success.html', {'order': order})


@login_required
def my_orders(request):
    """HANYA customer yang bisa lihat orders mereka"""
    if request.user.is_superuser:
        messages.warning(request, 'Admin cannot view customer orders.')
        return redirect('admin_dashboard')
    
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'my_orders.html', {'orders': orders})


# ========== ADMIN VIEWS ==========
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Custom admin dashboard"""
    # Get all orders
    orders = Order.objects.all().order_by('-created_at')
    
    # Calculate statistics
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status='selesai').count()
    pending_orders = Order.objects.filter(status='pending').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    
    # Calculate total revenue
    revenue_result = Order.objects.filter(status='selesai').aggregate(
        total=Sum('total_price')
    )
    total_revenue = revenue_result['total'] or 0
    
    # Calculate average order value
    avg_result = Order.objects.filter(status='selesai').aggregate(
        avg=Avg('total_price')
    )
    avg_order_value = avg_result['avg'] or 0
    
    # Get recent orders for display
    recent_orders = orders[:10]
    
    # Popular items
    popular_items = Menu.objects.annotate(
        total_sold=Sum('orderitem__quantity')
    ).order_by('-total_sold')[:5]
    
    context = {
        'orders': recent_orders,
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'cancelled_orders': cancelled_orders,
        'total_revenue': total_revenue,
        'avg_order_value': avg_order_value,
        'popular_items': popular_items,
    }
    return render(request, 'admin/admin_dashboard.html', context)


@user_passes_test(is_admin)
def update_order_status(request, order_id):
    """Admin update order status"""
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        form = UpdateOrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f'Order #{order.id} status updated to {order.status}.')
            
            # Jika ada parameter next, redirect ke sana
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('admin_dashboard')
    else:
        form = UpdateOrderStatusForm(instance=order)

    context = {
        'form': form,
        'order': order,
        'next': request.GET.get('next', '')
    }
    return render(request, 'admin/update_status.html', context)


@user_passes_test(is_admin)
def report(request):
    """Sales report"""
    # Filter by date jika ada
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    orders = Order.objects.filter(status='selesai')
    
    if date_from:
        orders = orders.filter(created_at__gte=date_from)
    if date_to:
        orders = orders.filter(created_at__lte=date_to)
    
    # Calculate totals
    total_income = orders.aggregate(total=Sum('total_price'))['total'] or 0
    order_count = orders.count()
    
    # Group by date
    orders_by_date = orders.values('created_at__date').annotate(
        daily_total=Sum('total_price'),
        order_count=Count('id')
    ).order_by('created_at__date')
    
    context = {
        'orders': orders,
        'total_income': total_income,
        'order_count': order_count,
        'orders_by_date': orders_by_date,
        'date_from': date_from or '',
        'date_to': date_to or '',
    }
    return render(request, 'admin/report.html', context)


@user_passes_test(is_admin)
def admin_order_detail(request, order_id):
    """Admin view order details"""
    order = get_object_or_404(Order, id=order_id)
    order_items = OrderItem.objects.filter(order=order)
    payment = Payment.objects.filter(order=order).first()

    context = {
        'order': order,
        'order_items': order_items,
        'payment': payment,
    }
    return render(request, 'admin/admin_order_detail.html', context)


@user_passes_test(is_admin)
def admin_menu_list(request):
    """Admin manage menu items"""
    menus = Menu.objects.all().order_by('name')
    
    # Filter by category jika ada
    category_id = request.GET.get('category')
    if category_id:
        menus = menus.filter(category_id=category_id)
    
    categories = Category.objects.all()
    
    context = {
        'menus': menus,
        'categories': categories,
    }
    return render(request, 'admin/menu_list.html', context)


@user_passes_test(is_admin)
def admin_menu_create(request):
    """Admin create new menu item"""
    if request.method == 'POST':
        form = MenuForm(request.POST, request.FILES)
        if form.is_valid():
            menu = form.save()
            messages.success(request, f'Menu "{menu.name}" berhasil ditambahkan.')
            return redirect('admin_menu_list')
    else:
        form = MenuForm()

    context = {
        'form': form,
        'mode': 'create',
        'title': 'Add New Menu',
    }
    return render(request, 'admin/menu_form.html', context)


@user_passes_test(is_admin)
def admin_menu_update(request, menu_id):
    """Admin update menu item"""
    menu = get_object_or_404(Menu, id=menu_id)

    if request.method == 'POST':
        form = MenuForm(request.POST, request.FILES, instance=menu)
        if form.is_valid():
            form.save()
            messages.success(request, f'Menu "{menu.name}" berhasil diperbarui.')
            return redirect('admin_menu_list')
    else:
        form = MenuForm(instance=menu)

    context = {
        'form': form,
        'mode': 'update',
        'menu': menu,
        'title': f'Edit Menu: {menu.name}',
    }
    return render(request, 'admin/menu_form.html', context)


@user_passes_test(is_admin)
def admin_menu_delete(request, menu_id):
    """Admin delete menu item"""
    menu = get_object_or_404(Menu, id=menu_id)

    if request.method == 'POST':
        menu_name = menu.name
        menu.delete()
        messages.success(request, f'Menu "{menu_name}" berhasil dihapus.')
        return redirect('admin_menu_list')

    context = {
        'menu': menu,
    }
    return render(request, 'admin/menu_confirm_delete.html', context)