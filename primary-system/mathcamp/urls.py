from django.urls import path

from . import arithmetic, views

urlpatterns = [
    path('', views.index, name='math-camp'),
    path('arithmetic/', arithmetic.overview, name='arithmetic'),
    path('arithmetic/practice/', arithmetic.practice, name='arithmetic-mixed'),
    path('arithmetic/<slug:slug>/', arithmetic.lesson_page, name='arithmetic-lesson'),
    path('arithmetic/<slug:slug>/practice/', arithmetic.practice, name='arithmetic-practice'),
    path('<slug:track_id>/', views.track, name='math-camp-track'),
]
