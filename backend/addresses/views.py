from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Address
from .serializers import AddressSerializer


class AddressListCreateView(generics.ListCreateAPIView):
    """List the current user's saved addresses or create a new one."""

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete one of the current user's addresses."""

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        was_default = instance.is_default
        user = instance.user
        with transaction.atomic():
            instance.delete()
            if was_default:
                next_address = Address.objects.filter(user=user).first()
                if next_address is not None:
                    next_address.is_default = True
                    next_address.save(update_fields=["is_default", "updated_at"])


class AddressSetDefaultView(APIView):
    """Mark one of the current user's saved addresses as the default."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        address = Address.objects.filter(pk=pk, user=request.user).first()
        if address is None:
            return Response(
                {"detail": "Address not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        address.is_default = True
        address.save()
        return Response(AddressSerializer(address).data, status=status.HTTP_200_OK)
