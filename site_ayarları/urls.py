from django.urls import path
from site_ayarları import views
from django.views.decorators.cache import cache_page
from .feeds import CategoryNewsFeed, LatestNewsFeed


urlpatterns = [
    path("rss/", cache_page(60 * 60)(LatestNewsFeed()), name="rss_feed"),
    path("rss/kategori/", cache_page(60 * 15)(CategoryNewsFeed()), name="rss_categories_feed"),
    path("rss/kategori/<slug:slug>/", cache_page(60 * 15)(CategoryNewsFeed()), name="rss_category_feed"),
    
]
