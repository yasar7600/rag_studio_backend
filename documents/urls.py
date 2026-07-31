from django.urls import path
from .views import DocumentListCreateView, DocumentDetailView, DocumentDestroyView

urlpatterns = [
    path('', DocumentListCreateView.as_view(), name='document_list_create'),
    path('<uuid:pk>/', DocumentDetailView.as_view(), name='document_detail'),
    path('<uuid:pk>/delete/', DocumentDestroyView.as_view(), name='document_destroy'),
]
