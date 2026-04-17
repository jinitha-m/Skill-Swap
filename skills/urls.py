from django.urls import path
from . import views

urlpatterns = [
    path('add/', views.add_skill, name='add_skill'),
    path('list/', views.list_skills, name='list_skills'),
    
]
