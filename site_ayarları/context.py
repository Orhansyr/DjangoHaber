
import json
from django.core.cache import cache
from site_ayarları.models import SiteSettings
from pages.models import Category, News, NewsImage




def menu(request):
    menus = Category.objects.filter(parent__isnull=True).prefetch_related("children")
    
    return {"menus": menus}
            


# Site ayarlarını önbelleğe alarak tüm şablonlarda kullanılabilir hale getirir
def site_settings(request):
    settings_obj = cache.get("site_settings")
    if settings_obj is None:
        settings_obj = SiteSettings.objects.first()
        cache.set("site_settings", settings_obj, 60 * 60 * 12)  # 12 saat boyunca önbellekte tut

    ad_haber_detay = None # haber detay sayfası için reklam
    ad_yazar_detay = None #yazar sayfası için reklam
    if settings_obj:
        ad_haber_detay = settings_obj.reklamlar.filter(position="haber_detay", is_active=True).first() # type: ignore
        ad_yazar_detay = settings_obj.reklamlar.filter(position="yazar_detay", is_active=True).first() # type: ignore
        
    return {
        "site_settings": settings_obj,
        "ad_haber_detay": ad_haber_detay,
        "ad_yazar_detay": ad_yazar_detay,
       
    }



# Kategorileri önbelleğe alarak tüm şablonlarda MENÜ olarak kullanılabilir hale getirir
def site_categories(request):
    categories = cache.get("categories")
    if not categories:
        categories = Category.objects.all()
        cache.set("categories", categories, 60 * 60 * 12)  # 12 saat boyunca önbellekte tut
    return {'categories': categories}




# (google yandex SEO için) global meta tags ve yapılandırılmış veri (structured data) sağlamak için context processor   
def site_structured_data(request):
    settings = cache.get('site_settings')
    categories = cache.get('site_categories')
    news = cache.get('news_cache')

    if not news:
        news= News.objects.filter(is_active=True).order_by('-published_date')[:10]
        cache.set('news_cache', news, 60*60*12) # 12 saat


    if not settings:
        settings = SiteSettings.objects.first()
        cache.set('site_settings', settings, timeout=60 * 60 * 24 * 3)  # 3 gün

    if not categories:
        categories = Category.objects.all()
        cache.set('site_categories', categories, timeout=60 * 60 * 24 * 3)

    if not settings:
        return {}

    has_part = []
    for category in categories:
        has_part.append({
            "@type": "SiteNavigationElement",
            "name": category.name,
            "url": f"{request.scheme}://{request.get_host()}/{category.slug}/"
        })

    item_list = []
    for index, item in enumerate(news, start=1):
        item_list.append({
            "@type": "ListItem",
            "position": index,
            "url": f"{request.scheme}://{request.get_host()}{item.get_absolute_url()}",
            "name": item.name,
        })

    structured_data = {
        "@context": "https://schema.org",
        "@type": "NewsMediaOrganization",
        "name": settings.site_name,
        "url": f"{request.scheme}://{request.get_host()}",
        "logo": settings.logo.url if settings.logo else None,
        "description": f"📢 {settings.description}" if settings.description else "📢 Guncel haberler ve son dakika gelismeleri.",
        "image": settings.favicon.url if settings.favicon else None,
        "hasPart": has_part,
        "itemListElement": item_list,
        
    }

    news_structured_data_json = None
    resolver_match = getattr(request, "resolver_match", None)
    if resolver_match and resolver_match.url_name == "news_detail":
        slug = resolver_match.kwargs.get("slug")
        if slug:
            news = (
                News.objects.filter(slug=slug, is_active=True)
                .select_related("category", "author")
                .prefetch_related("images")
                .first()
            )
            if news:
                news_url = request.build_absolute_uri(news.get_absolute_url())
                image_url = None
                first_image = NewsImage.objects.filter(news=news).order_by("order").first()
                if first_image and first_image.image:
                    image_url = request.build_absolute_uri(first_image.image.url)

                publisher = {
                    "@type": "Organization",
                    "name": settings.site_name if settings.site_name else request.get_host(),
                }
                if settings.logo:
                    publisher["logo"] = {
                        "@type": "ImageObject",
                        "url": request.build_absolute_uri(settings.logo.url),
                    }

                news_article_schema = {
                    "@context": "https://schema.org",
                    "@type": "NewsArticle",
                    "headline": f"📰 {news.name}",
                    "mainEntityOfPage": {
                        "@type": "WebPage",
                        "@id": news_url,
                    },
                    "datePublished": news.published_date.isoformat(),
                    "dateModified": news.published_date.isoformat(),
                    "author": {
                        "@type": "Person",
                        "name": news.author.name if news.author and news.author.name else "Editor",
                    },
                    "publisher": publisher,
                    "articleSection": news.category.name if news.category else "Genel",
                    "url": news_url,
                }

                if image_url:
                    news_article_schema["image"] = [image_url]

                if settings.description:
                    news_article_schema["description"] = settings.description

                news_structured_data_json = json.dumps(news_article_schema, ensure_ascii=False)

    return {
        "site_structured_data": structured_data,
        "site_structured_data_json": json.dumps(structured_data, ensure_ascii=False),
        "news_structured_data_json": news_structured_data_json,
    }



# hava durumu verisini önbelleğe alarak tüm şablonlarda kullanılabilir hale getirir (header'da gösterilecek)

import requests


def hava_durumu(request):
    api_key = '6ccf66b2e07949e4946171749260104'
    city = 'Bursa'  # Dinamik hale getirilebilir
    url = f'http://api.weatherapi.com/v1/current.json?key={api_key}&q={city}&lang=tr'
    
    try:
        response = requests.get(url)
        data = response.json()
        
        weather_data = {
            'city': data['location']['name'],
            'temp': int(data['current']['temp_c']),
            'description': data['current']['condition']['text'],
            'icon': data['current']['condition']['icon'],
            'last_updated': data['current']['last_updated'],
        }
    except:
        weather_data = None

    return {"weather": weather_data}


# Geriye donuk uyumluluk: ayarlarda weather_for_bursa kullaniliyorsa ayni veriyi don.
def weather_for_bursa(request):
    return hava_durumu(request)