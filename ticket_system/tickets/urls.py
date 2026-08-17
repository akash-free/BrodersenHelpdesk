from django.urls import path
from . import views

app_name = 'tickets'

urlpatterns = [
    path('', views.ticket_list_view, name='list'),
    path('create/', views.ticket_create_view, name='create'),
    path('<int:pk>/', views.ticket_detail_view, name='detail'),
    path('<int:pk>/edit/', views.ticket_edit_view, name='edit'),

    # Categories (admin)
    path('categories/', views.category_list_view, name='category_list'),
    path('categories/create/', views.category_create_view, name='category_create'),
    path('categories/<int:pk>/edit/', views.category_edit_view, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete_view, name='category_delete'),
]
