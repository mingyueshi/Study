from django.urls import path

from . import mind_maps, tree, tree_bank, tree_growth, tree_review, tree_visits, views

urlpatterns = [
    path('', views.page, name='scenario-words'),
    path('tree/', tree.tree_page, name='words-tree'),
    path('tree/bank/<str:version>.json', tree_bank.bank_page, name='words-tree-bank'),
    path('tree/growth/', tree_growth.growth_page, name='words-tree-growth'),
    path('tree/api/visit/', tree_visits.submit_visit, name='words-tree-visit'),
    path('tree/api/attempt/', tree_review.submit_attempt, name='words-tree-attempt'),
    path('maps/', mind_maps.page, name='word-mind-maps'),
    path('api/state/', views.state, name='scenario-words-state'),
    path('api/learn/', views.learn, name='scenario-words-learn'),
]
