from django.urls import path
from . import views

urlpatterns = [
    path('add/', views.add_user, name='add_user'),
    path('list/', views.list_users, name='list_users'),
     path('signup/', views.signup_view, name='signup'),
     path('login/', views.login_view, name='login'),
     path('profile/', views.get_profile, name='get_profile'),
     path('profile/update/', views.update_profile, name='update_profile'),
     path('recommend/', views.recommend_tutors, name='recommend_tutors'),
     path('assign/', views.assign_top_tutor, name='assign_top_tutor'),
     path('request/', views.request_to_teach, name='request_to_teach'),
     path('skill_test/generate/', views.generate_skill_test, name='skill_test_generate'),
     path('skill_test/submit/', views.submit_skill_test, name='skill_test_submit'),

]
