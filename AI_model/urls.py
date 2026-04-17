from django.urls import path
from AI_model import views
from django.urls import path
from .views import recommend
urlpatterns = [ path('', recommend) ]




urlpatterns = [
    path('get_skills/', views.get_skills, name='get_skills'),
    path('recommend/', views.recommend, name='recommend'),
     path('skills/', views.get_skills, name='get_skills'),
]

    
    
