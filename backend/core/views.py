from django.http import JsonResponse


def home(request):
    return JsonResponse({
        "success": True,
        "project": "HotelAI",
        "message": "HotelAI backend is running.",
        "version": "1.0.0",
        "endpoints": {
            "health": "/api/health/",
            "admin": "/admin/",
            "api": "/api/",
            "ai": "/api/ai/",
            "frontend": "http://localhost:5173",
        },
    })


def health_check(request):
    return JsonResponse({
        "success": True,
        "project": "HotelAI",
        "message": "HotelAI backend is running successfully!",
        "version": "1.0.0",
    })
