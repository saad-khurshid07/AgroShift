from django.contrib.auth import authenticate, login, logout, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "locale"]
        read_only_fields = ["id", "email"]


class Credentials(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)


@method_decorator(csrf_protect, name="dispatch")
class SessionEntry(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Credentials
    signup = False

    @extend_schema(request=Credentials, responses={200: ProfileSerializer, 201: ProfileSerializer})
    def post(self, request):
        credentials = self.get_serializer(data=request.data)
        credentials.is_valid(raise_exception=True)
        email = credentials.validated_data["email"].lower()
        password = credentials.validated_data["password"]
        if self.signup:
            try:
                password_validation.validate_password(password, User(email=email))
                with transaction.atomic():
                    user = User.objects.create_user(email, password)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": exc.messages}) from exc
            except IntegrityError:
                return Response({"code": "signup_unavailable"}, status=status.HTTP_409_CONFLICT)
        else:
            user = authenticate(request, email=email, password=password)
            if user is None:
                return Response({"code": "invalid_credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        login(request, user)
        return Response(
            ProfileSerializer(user).data, status=status.HTTP_201_CREATED if self.signup else status.HTTP_200_OK,
        )


class CsrfView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    http_method_names = ["get", "patch", "options"]

    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
