from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Book, Subscriber, Cart, CartItem, Order


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'book_count', 'created_at']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

    def book_count(self, obj):
        return obj.books.count()
    book_count.short_description = 'Books'


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['cover_preview', 'title', 'author', 'category', 'price', 'stock', 'is_best_seller', 'is_new_arrival', 'rating']
    list_filter = ['category', 'is_best_seller', 'is_new_arrival', 'is_audiobook']
    search_fields = ['title', 'author', 'isbn']
    list_editable = ['price', 'stock', 'is_best_seller', 'is_new_arrival']
    fieldsets = (
        ('Book Info', {'fields': ('title', 'author', 'category', 'description', 'isbn')}),
        ('Cover Image', {'fields': ('cover_image', 'cover_url'), 'description': 'Either upload an image OR paste an external URL'}),
        ('Pricing & Stock', {'fields': ('price', 'stock', 'rating')}),
        ('Featured Sections', {'fields': ('is_best_seller', 'is_new_arrival', 'is_audiobook')}),
    )

    def cover_preview(self, obj):
        url = obj.get_cover()
        if url:
            return format_html('<img src="{}" style="width:40px;height:55px;object-fit:cover;border-radius:5px;box-shadow:0 2px 6px rgba(0,0,0,0.2)">', url)
        return format_html('<div style="width:40px;height:55px;background:#6c63ff;border-radius:5px;display:flex;align-items:center;justify-content:center;color:#fff;font-size:1.1rem">📚</div>')
    cover_preview.short_description = 'Cover'


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ['email', 'subscribed_at', 'is_active']
    list_filter = ['is_active']
    search_fields = ['email']


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['book', 'quantity', 'get_subtotal']

    def get_subtotal(self, obj):
        return f"₹{obj.get_subtotal()}"
    get_subtotal.short_description = 'Subtotal'


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['session_key', 'created_at', 'item_count']
    inlines = [CartItemInline]

    def item_count(self, obj):
        return obj.items.count()
    item_count.short_description = 'Items'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'full_name', 'email', 'total_amount', 'ordered_at', 'status_badge']
    list_filter = ['is_paid']
    search_fields = ['full_name', 'email']
    readonly_fields = ['ordered_at']

    def status_badge(self, obj):
        if obj.is_paid:
            return format_html('<span style="background:#d1fae5;color:#059669;padding:3px 12px;border-radius:50px;font-size:.78rem;font-weight:700">✓ Paid</span>')
        return format_html('<span style="background:#fee2e2;color:#dc2626;padding:3px 12px;border-radius:50px;font-size:.78rem;font-weight:700">Pending</span>')
    status_badge.short_description = 'Status'
