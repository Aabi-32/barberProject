from django.db.models import Avg, Count
from rest_framework import generics, mixins, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .permissions import IsAdmin
from .serializers import (
    AdminUserSerializer,
    BarberDirectorySerializer,
    MeSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .service import confirm_password_reset, request_password_reset


class RegisterView(generics.CreateAPIView):
  
    
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]  # noqa: RUF012

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)


        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )
  


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH the authenticated user's own profile."""

    serializer_class = MeSerializer
    permission_classes = [IsAuthenticated]  # noqa: RUF012
    http_method_names = ['get', 'patch', 'head', 'options']  # noqa: RUF012

    def get_object(self):
        return self.request.user


class BarbersView(mixins.ListModelMixin, mixins.RetrieveModelMixin, GenericViewSet):
    """Read-only barber directory (name, photo, bio, rating) so customers can
    browse and pick a barber before looking at their timeslots."""

    serializer_class = BarberDirectorySerializer
    permission_classes = [IsAuthenticated]  # noqa: RUF012

    def get_queryset(self):
        return (
            User.objects
            .filter(role='barber', is_active=True, barber_profile__isnull=False)
            .select_related('barber_profile')
            .annotate(
                average_rating=Avg('barber_appointments__review__rating'),
                review_count=Count('barber_appointments__review'),
            )
            .order_by('first_name', 'last_name')
        )


class AdminUsersView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, GenericViewSet):
    """Admin user directory/management: list everyone, promote/demote a
    role, or deactivate an account. Everything else stays read-only
    here too — only `role` and `is_active` can be changed."""

    serializer_class = AdminUserSerializer
    permission_classes = [IsAdmin]  # noqa: RUF012
    http_method_names = ['get', 'patch', 'head', 'options']  # noqa: RUF012

    def get_queryset(self):
        queryset = User.objects.all().order_by('email')

        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)

        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() in ('true', '1'))

        return queryset


class PasswordResetRequestView(APIView):
    permission_classes= [ AllowAny ]
    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)

        request_password_reset(email=email)

        return Response({"message": "Email will be send if this email is registered"}, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    permission_classes =[ AllowAny ]
    def post(self , request):
       email = request.data.get('email')
       otp_number= request.data.get('otp_number')
       new_password= request.data.get('new_password')

       if not all([email, new_password, otp_number]):
           return Response({"error": "Email , OTP , and New password are all Required"},status=status.HTTP_400_BAD_REQUEST)

       success , message = confirm_password_reset(
           email=email,
           OTP=otp_number , 
           new_password=new_password
       )

       if not success :
           return Response({"error": message}, status=status.HTTP_400_BAD_REQUEST)

       return Response({"message": message}, status=status.HTTP_200_OK)