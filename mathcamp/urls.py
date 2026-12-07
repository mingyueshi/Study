from django.urls import path

from . import angle_course, arithmetic, views

urlpatterns = [
    path('', views.index, name='math-camp'),
    path('arithmetic/', arithmetic.overview, name='arithmetic'),
    path('arithmetic/practice/', arithmetic.practice, name='arithmetic-mixed'),
    path('arithmetic/<slug:slug>/', arithmetic.lesson_page, name='arithmetic-lesson'),
    path('arithmetic/<slug:slug>/practice/', arithmetic.practice, name='arithmetic-practice'),
    path('triangle-angles/', angle_course.overview, name='triangle-angles'),
    path('triangle-angles/practice/', angle_course.practice, name='triangle-angles-mixed'),
    path('triangle-angles/<slug:slug>/', angle_course.lesson_page, name='triangle-angles-lesson'),
    path('triangle-angles/<slug:slug>/practice/', angle_course.practice, name='triangle-angles-practice'),
    path('<slug:track_id>/', views.track, name='math-camp-track'),
]
