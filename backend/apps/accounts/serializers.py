from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from apps.core.models import Branch, Business, SystemSetting, Warehouse
from apps.accounts.models import Permission, Role, User


class BusinessSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = [
            "id",
            "name",
            "tin_number",
            "vrn_number",
            "phone",
            "email",
            "address",
            "region",
            "country",
            "default_currency",
            "timezone",
            "is_active",
        ]


class BranchSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "business", "name", "code", "region", "is_main", "is_active"]
        read_only_fields = ["business"]


class UserProfileSerializer(serializers.ModelSerializer):
    business = BusinessSummarySerializer(read_only=True)
    branch = BranchSummarySerializer(read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True, default=None)
    role_slug = serializers.CharField(source="role.slug", read_only=True, default=None)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "phone",
            "business",
            "branch",
            "role",
            "role_name",
            "role_slug",
            "permissions",
            "is_active",
            "last_login",
        ]

    def get_permissions(self, obj: User) -> list[str]:
        if obj.is_superuser or (obj.role and obj.role.slug == "super-administrator"):
            return list(Permission.objects.values_list("code", flat=True))
        if not obj.role:
            return []
        return list(obj.role.permissions.values_list("code", flat=True))


class BusinessRegistrationSerializer(serializers.Serializer):
    business_name = serializers.CharField(max_length=200)
    tin_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    vrn_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    business_phone = serializers.CharField(max_length=30)
    business_email = serializers.EmailField()
    address = serializers.CharField()
    region = serializers.CharField(max_length=100, default="Dar es Salaam")
    country = serializers.CharField(max_length=100, default="Tanzania")
    default_currency = serializers.CharField(max_length=10, default="TZS")
    timezone = serializers.CharField(max_length=64, default="Africa/Dar_es_Salaam")

    owner_full_name = serializers.CharField(max_length=200)
    owner_email = serializers.EmailField()
    owner_phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    owner_password = serializers.CharField(min_length=10, write_only=True)

    def validate_owner_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        business = Business.objects.create(
            name=validated_data["business_name"].strip(),
            tin_number=validated_data.get("tin_number", "").strip(),
            vrn_number=validated_data.get("vrn_number", "").strip(),
            phone=validated_data["business_phone"].strip(),
            email=validated_data["business_email"].strip().lower(),
            address=validated_data["address"].strip(),
            region=validated_data.get("region", "Dar es Salaam").strip(),
            country=validated_data.get("country", "Tanzania").strip(),
            default_currency=validated_data.get("default_currency", "TZS").strip() or "TZS",
            timezone=validated_data.get("timezone", "Africa/Dar_es_Salaam").strip() or "Africa/Dar_es_Salaam",
        )

        main_branch = Branch.objects.create(
            business=business,
            name="Main Branch",
            code="MAIN-01",
            phone=business.phone,
            email=business.email,
            address=business.address,
            region=business.region,
            is_main=True,
        )

        Warehouse.objects.create(
            business=business,
            branch=main_branch,
            name="Main Warehouse",
            code="WH-01",
            location=business.address,
        )

        SystemSetting.objects.create(
            business=business,
            currency_code=business.default_currency,
            currency_symbol=business.default_currency,
            timezone=business.timezone,
        )

        owner_role, _ = Role.objects.get_or_create(
            business=business,
            slug=slugify("Business Owner"),
            defaults={
                "name": "Business Owner",
                "description": "Full access to business operations, settings, and users.",
                "is_system_role": True,
            },
        )
        all_perms = Permission.objects.all()
        if all_perms.exists():
            owner_role.permissions.set(all_perms)

        user = User.objects.create_user(
            email=validated_data["owner_email"],
            password=validated_data["owner_password"],
            full_name=validated_data["owner_full_name"].strip(),
            phone=validated_data.get("owner_phone", "").strip(),
            business=business,
            branch=main_branch,
            role=owner_role,
        )
        return user


class ERPTOkenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"

    @classmethod
    def get_token(cls, user: User):
        token = super().get_token(user)
        token["email"] = user.email
        token["full_name"] = user.full_name
        token["business_id"] = user.business_id
        token["branch_id"] = user.branch_id
        token["role"] = user.role.slug if user.role else None
        return token

    def validate(self, attrs):
        if "email" in attrs and isinstance(attrs["email"], str):
            attrs["email"] = attrs["email"].strip().lower()
        data = super().validate(attrs)
        request = self.context.get("request")
        if request:
            ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
            if ip:
                User.objects.filter(pk=self.user.pk).update(last_login_ip=ip)
                self.user.last_login_ip = ip
        data["user"] = UserProfileSerializer(self.user, context=self.context).data
        return data
