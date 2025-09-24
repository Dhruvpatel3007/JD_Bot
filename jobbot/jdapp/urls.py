from django.urls import path
from .views import generate_jd

urlpatterns = [
    path("", generate_jd, name="generate_jd"),
]
