from django.urls import path

from .views import AddressDetailView, AddressListCreateView, AddressSetDefaultView


urlpatterns = [
    path("", AddressListCreateView.as_view(), name="address_list_create"),
    path("<int:pk>/", AddressDetailView.as_view(), name="address_detail"),
    path(
        "<int:pk>/set-default/",
        AddressSetDefaultView.as_view(),
        name="address_set_default",
    ),
]
