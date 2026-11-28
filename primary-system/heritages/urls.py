from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='heritages'),
    path('sites/<slug:site_id>/', views.site_detail, name='heritages-site'),
    path('globe/', views.globe, name='heritages-globe'),
    path('quiz/', views.quiz, name='heritages-quiz'),
    path('api/report/', views.report, name='heritages-report'),
]
