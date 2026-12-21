from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from rest_framework import permissions, status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from config.apiset.models import AccountProfile
from config.serializers import (
    AccountIdSerializer, GroupSerializer, ProfileSerializer, ProfileUpdateSerializer,
    SignupSerializer, UserSerializer,
)


def account_id_exists(account_id):
    return AccountProfile.objects.filter(account_id=account_id).exists() or User.objects.filter(
        username__iexact=account_id,
    ).exists()


def signup_conflict(account_id):
    if account_id_exists(account_id):
        return Response(
            {"code": "ACCOUNT_ID_ALREADY_REGISTERED", "message": "このアカウントIDはすでに使用されています。"},
            status=status.HTTP_409_CONFLICT,
        )
    return None


class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """

    queryset = User.objects.all().order_by("-date_joined")
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]

    def register(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account_id = serializer.validated_data["accountId"]
        conflict = signup_conflict(account_id)
        if conflict is not None:
            return conflict

        try:
            with transaction.atomic():
                user = serializer.save()
        except IntegrityError:
            conflict = signup_conflict(account_id)
            if conflict is not None:
                return conflict
            raise
        return Response(ProfileSerializer(user).data, status=status.HTTP_201_CREATED)


class GroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows groups to be viewed or edited.
    """

    queryset = Group.objects.all().order_by("name")
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAdminUser]

class LoginSerializer(AuthTokenSerializer):
    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except ValidationError:
            username = attrs["username"]
            profile = AccountProfile.objects.select_related("user").filter(
                account_id=username.lower(),
            ).first()
            if profile is None or profile.user.username == username:
                raise
            return super().validate({**attrs, "username": profile.user.username})


class LoginView(ObtainAuthToken):
    authentication_classes = []
    serializer_class = LoginSerializer


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([permissions.IsAuthenticated])
def logout_view(request):
    request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([permissions.AllowAny])
def account_id_availability(request):
    serializer = AccountIdSerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    return Response({"available": not account_id_exists(serializer.validated_data["accountId"])})


@api_view(["GET", "PUT", "PATCH"])
@authentication_classes([TokenAuthentication])
@permission_classes([permissions.IsAuthenticated])
def profile_view(request):
    user = request.user
    if request.method != "GET":
        serializer = ProfileUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            serializer.save()
            if serializer.validated_data.get("password") is not None:
                Token.objects.filter(user=user).delete()
    return Response(ProfileSerializer(user).data)
