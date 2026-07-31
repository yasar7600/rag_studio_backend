from django.urls import path
from .views import ChatListCreateView, ChatDetailView, SendMessageView

urlpatterns = [
    path('', ChatListCreateView.as_view(), name='chat_list_create'),
    path('<uuid:pk>/', ChatDetailView.as_view(), name='chat_detail'),
    path('<uuid:pk>/message/', SendMessageView.as_view(), name='chat_send_message'),
]
