from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from pathlib import Path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('users.urls')),
    path('api/skills/', include('skills.urls')),
    path('api/recommendations/', include('recommendations.urls')),
    path('api/ai/', include('AI_model.urls')),
    path('api/recommend/', include('AI_model.urls')),
    path('slides/', TemplateView.as_view(template_name='slides.html'), name='slides'),
    # App UI routes
    path('app/signup/', TemplateView.as_view(template_name='auth_signup.html'), name='app-signup'),
    path('app/login/', TemplateView.as_view(template_name='auth_login.html'), name='app-login'),
    path('app/dashboard/', TemplateView.as_view(template_name='dashboard.html'), name='app-dashboard'),
    path('app/profile/', TemplateView.as_view(template_name='profile.html'), name='app-profile'),
    path('app/recommend/', TemplateView.as_view(template_name='recommend.html'), name='app-recommend'),
    path('app/assign/', TemplateView.as_view(template_name='assign.html'), name='app-assign'),
    path('app/skill-test/', TemplateView.as_view(template_name='skill_test.html'), name='app-skill-test'),
    
    # Root URL - redirect to signup
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
]

# Serve frontend build index.html at root if available (after `npm run build`)
build_index = Path(__file__).resolve().parent.parent / 'frontend' / 'build' / 'index.html'
if build_index.exists():
    urlpatterns += [
        path('', TemplateView.as_view(template_name='index.html'), name='spa'),
    ]
