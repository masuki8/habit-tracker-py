from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from config.apiset.models import AccountProfile


class UserSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = User
        fields = ["url", "username", "email", "groups"]


class GroupSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Group
        fields = ["url", "name"]


class AccountIdSerializer(serializers.Serializer):
    accountId = serializers.RegexField(r"\A[a-z0-9_]{3,30}\Z")


class SignupSerializer(AccountIdSerializer):
    name = serializers.CharField(min_length=2, max_length=150)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        user = User(username=attrs["accountId"], first_name=attrs["name"])
        try:
            validate_password(attrs["password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs

    def create(self, validated_data):
        account_id = validated_data["accountId"]
        user = User.objects.create_user(
            username=account_id, first_name=validated_data["name"],
            password=validated_data["password"],
        )
        AccountProfile.objects.create(user=user, account_id=account_id)
        return user


class ProfileSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    accountId = serializers.SerializerMethodField(method_name="get_account_id")

    class Meta:
        model = User
        fields = ["id", "accountId", "name", "email"]

    def get_name(self, user):
        return user.first_name or user.username

    def get_account_id(self, user):
        profile = getattr(user, "habit_profile", None)
        return profile.account_id if profile else user.username


class ProfileUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=150, required=False)
    password = serializers.CharField(
        write_only=True, max_length=128, trim_whitespace=False, allow_null=True, required=False,
    )

    def validate_password(self, password):
        if password is not None:
            validate_password(password, self.instance)
        return password

    def update(self, instance, validated_data):
        update_fields = []
        if "name" in validated_data:
            instance.first_name = validated_data["name"]
            update_fields.append("first_name")
        if validated_data.get("password") is not None:
            instance.set_password(validated_data["password"])
            update_fields.append("password")
        if update_fields:
            instance.save(update_fields=update_fields)
        return instance
