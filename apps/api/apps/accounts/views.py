"""Account-scoped endpoints."""
from __future__ import annotations

from rest_framework import generics

from .models import User
from .serializers import MeSerializer


class MeView(generics.RetrieveAPIView):
    serializer_class = MeSerializer

    def get_object(self) -> User:
        return self.request.user  # type: ignore[return-value]
