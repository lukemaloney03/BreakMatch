"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from breakmatch import views as breakmatch_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path('health/', breakmatch_views.health),
    path('server_info/', breakmatch_views.server_info),
    path('', breakmatch_views.dashboard),
    path('profile/', breakmatch_views.profile),
    path('boards/save/', breakmatch_views.save_board),
    path('boards/<int:board_id>/delete/', breakmatch_views.delete_board),
    path('spots/save/', breakmatch_views.save_spot),
    path('spots/<int:preference_id>/delete/', breakmatch_views.delete_spot),
    path('sessions/save/', breakmatch_views.save_session),
    path('sessions/<int:session_id>/delete/', breakmatch_views.delete_session),
    path('about/', breakmatch_views.about),
    path('join/', breakmatch_views.user_join),
    path('login/', breakmatch_views.user_login),
    path('logout/', breakmatch_views.user_logout),
]
