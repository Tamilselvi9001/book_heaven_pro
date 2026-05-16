import json
import requests
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Avg
from django.conf import settings
from django.core.files.base import ContentFile
from .models import Book, Category, Subscriber, Cart, CartItem, Order, UserProfile, Wishlist, Review


# ─── Helpers ────────────────────────────────────────────────────────────────
def get_or_create_cart(request):
    if not request.session.session_key:
        request.session.create()
    cart, _ = Cart.objects.get_or_create(session_key=request.session.session_key)
    return cart

def get_cart_count(request):
    if not request.session.session_key:
        return 0
    try:
        cart = Cart.objects.get(session_key=request.session.session_key)
        return cart.items.count()
    except Cart.DoesNotExist:
        return 0

def base_context(request):
    return {
        'categories': Category.objects.all(),
        'cart_count': get_cart_count(request),
    }


# ─── Auth ────────────────────────────────────────────────────────────────────
def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        fname = request.POST.get('first_name', '').strip()
        lname = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')
        if password != confirm:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'store/signup.html', base_context(request))
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered! Please login.')
            return redirect('login')
        username = email.split('@')[0]
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1
        user = User.objects.create_user(username=username, email=email, password=password,
                                         first_name=fname, last_name=lname)
        UserProfile.objects.create(user=user)
        login(request, user)
        messages.success(request, f'Welcome to BookHaven, {fname}! 🎉')
        return redirect('home')
    return render(request, 'store/signup.html', base_context(request))


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(request, username=user_obj.username, password=password)
            if user:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}! 👋')
                return redirect(request.GET.get('next', 'home'))
            else:
                messages.error(request, 'Incorrect password. Please try again.')
        except User.DoesNotExist:
            messages.error(request, 'No account found with this email.')
    return render(request, 'store/login.html', base_context(request))


def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    orders = Order.objects.filter(email=request.user.email).order_by('-ordered_at')
    wishlist = Wishlist.objects.filter(user=request.user).select_related('book')
    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', request.user.first_name)
        request.user.last_name = request.POST.get('last_name', request.user.last_name)
        request.user.save()
        profile.phone = request.POST.get('phone', profile.phone)
        profile.address = request.POST.get('address', profile.address)
        profile.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    ctx = base_context(request)
    ctx.update({'profile': profile, 'orders': orders, 'wishlist': wishlist})
    return render(request, 'store/profile.html', ctx)


# ─── Home ────────────────────────────────────────────────────────────────────
def home(request):
    best_sellers = Book.objects.filter(is_best_seller=True)[:8]
    new_arrivals = Book.objects.filter(is_new_arrival=True)[:8]
    audiobooks   = Book.objects.filter(is_audiobook=True)[:4]
    featured_cats = Category.objects.all()[:6]
    ctx = base_context(request)
    ctx.update({'best_sellers': best_sellers, 'new_arrivals': new_arrivals,
                'audiobooks': audiobooks, 'featured_cats': featured_cats})
    return render(request, 'store/home.html', ctx)


# ─── Books ───────────────────────────────────────────────────────────────────
def book_list(request):
    books = Book.objects.all()
    category_slug = request.GET.get('category', '')
    search_query  = request.GET.get('q', '')
    sort_by       = request.GET.get('sort', '')
    selected_category = None

    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        books = books.filter(category=selected_category)
    if search_query:
        books = books.filter(Q(title__icontains=search_query) | Q(author__icontains=search_query))
    if sort_by == 'price_asc':
        books = books.order_by('price')
    elif sort_by == 'price_desc':
        books = books.order_by('-price')
    elif sort_by == 'rating':
        books = books.order_by('-rating')
    elif sort_by == 'newest':
        books = books.order_by('-created_at')

    ctx = base_context(request)
    ctx.update({'books': books, 'selected_category': selected_category,
                'search_query': search_query, 'sort_by': sort_by})
    return render(request, 'store/book_list.html', ctx)


def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    reviews = book.reviews.select_related('user').order_by('-created_at')
    related = Book.objects.filter(category=book.category).exclude(pk=pk)[:4]
    ai_summary = None
    in_wishlist = False
    user_reviewed = False

    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(user=request.user, book=book).exists()
        user_reviewed = Review.objects.filter(user=request.user, book=book).exists()

    if request.method == 'POST':
        if 'get_summary' in request.POST:
            ai_summary = get_book_summary(book.title, book.author)
        elif 'submit_review' in request.POST and request.user.is_authenticated and not user_reviewed:
            rating  = int(request.POST.get('rating', 5))
            comment = request.POST.get('comment', '').strip()
            if comment:
                Review.objects.create(book=book, user=request.user, rating=rating, comment=comment)
                avg = book.reviews.aggregate(Avg('rating'))['rating__avg']
                book.rating = round(avg, 1)
                book.save()
                messages.success(request, 'Review submitted!')
                return redirect('book_detail', pk=pk)

    ctx = base_context(request)
    ctx.update({'book': book, 'ai_summary': ai_summary, 'reviews': reviews,
                'related': related, 'in_wishlist': in_wishlist, 'user_reviewed': user_reviewed})
    return render(request, 'store/book_detail.html', ctx)


def get_book_summary(title, author):
    api_key = getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key or api_key == 'YOUR_GEMINI_API_KEY_HERE':
        return f"📖 '{title}' by {author} is a highly acclaimed book loved by readers worldwide. Add your Gemini API key in settings.py to enable real AI summaries."
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
        payload = {"contents": [{"parts": [{"text": f"Give a compelling 3-4 sentence summary of the book '{title}' by {author}."}]}]}
        r = requests.post(url, json=payload, timeout=10)
        return r.json()['candidates'][0]['content']['parts'][0]['text']
    except:
        return "Could not fetch AI summary at this time. Please try again."


# ─── Cart ────────────────────────────────────────────────────────────────────
def add_to_cart(request, pk):
    book = get_object_or_404(Book, pk=pk)
    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(cart=cart, book=book)
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f'"{book.title}" added to cart! 🛒')
    return redirect(request.META.get('HTTP_REFERER', 'home'))

def remove_from_cart(request, item_id):
    get_object_or_404(CartItem, pk=item_id).delete()
    messages.success(request, 'Item removed from cart.')
    return redirect('cart')

def cart_view(request):
    cart  = get_or_create_cart(request)
    items = cart.items.select_related('book').all()
    ctx   = base_context(request)
    ctx.update({'cart': cart, 'items': items, 'total': cart.get_total()})
    return render(request, 'store/cart.html', ctx)

def checkout(request):
    cart  = get_or_create_cart(request)
    items = cart.items.select_related('book').all()
    if not items:
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart')
    if request.method == 'POST':
        order = Order.objects.create(
            session_key=request.session.session_key,
            full_name=request.POST.get('full_name'),
            email=request.POST.get('email'),
            address=request.POST.get('address'),
            total_amount=cart.get_total(),
            is_paid=True,
        )
        cart.items.all().delete()
        messages.success(request, f'Order #{order.id} placed successfully!')
        return redirect('order_success', order_id=order.id)
    ctx = base_context(request)
    ctx.update({'items': items, 'total': cart.get_total()})
    return render(request, 'store/checkout.html', ctx)

def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    ctx   = base_context(request)
    ctx['order'] = order
    return render(request, 'store/order_success.html', ctx)


# ─── Wishlist ─────────────────────────────────────────────────────────────────
@login_required
def toggle_wishlist(request, pk):
    book = get_object_or_404(Book, pk=pk)
    obj, created = Wishlist.objects.get_or_create(user=request.user, book=book)
    if not created:
        obj.delete()
        messages.info(request, f'Removed from wishlist.')
    else:
        messages.success(request, f'Added to wishlist! ❤️')
    return redirect(request.META.get('HTTP_REFERER', 'book_detail'))


# ─── Subscribe ────────────────────────────────────────────────────────────────
def subscribe(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        if email:
            _, created = Subscriber.objects.get_or_create(email=email)
            if created:
                messages.success(request, 'Subscribed successfully! 🎉')
            else:
                messages.info(request, 'Already subscribed!')
    return redirect(request.META.get('HTTP_REFERER', 'home'))
