from django.urls import path

from . import mind_maps, tree, views

urlpatterns = [
    path('', views.page, name='scenario-words'),
    path('tree/', tree.tree_page, name='words-tree'),
    path('maps/', mind_maps.page, name='word-mind-maps'),
    path('api/state/', views.state, name='scenario-words-state'),
    path('api/learn/', views.learn, name='scenario-words-learn'),
]
