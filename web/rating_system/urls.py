from django.urls import path
from rating_system import views

urlpatterns = [
    path('review/create/', views.create_review, name='create-review'),
]
