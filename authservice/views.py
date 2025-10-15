from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import Listing, Provider
from .serializers import RegisterSerializer, CustomTokenObtainPairSerializer, ListingSerializer, ProviderSerializer,UserSerializer

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        if self.request.user.role != 'owner':
            return Response({'error': 'Only owners can create listings'}, status=status.HTTP_403_FORBIDDEN)
        serializer.save(owner=self.request.user)

    def get_queryset(self):
        # Filter by role or query params (e.g., lat/lng, price)
        if self.request.user.role == 'owner':
            return self.queryset.filter(owner=self.request.user)
        # Example: Filter by lat/lng (approximate for CockroachDB)
        lat = self.request.query_params.get('lat')
        lng = self.request.query_params.get('lng')
        if lat and lng:
            lat, lng = float(lat), float(lng)
            # Basic range filter (not as precise as PostGIS)
            return self.queryset.filter(lat__range=(lat-0.05, lat+0.05), lng__range=(lng-0.05, lng+0.05))
        return self.queryset

class ProviderViewSet(viewsets.ModelViewSet):
    queryset = Provider.objects.all()
    serializer_class = ProviderSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        if self.request.user.role != 'provider':
            return Response({'error': 'Only providers can create profiles'}, status=status.HTTP_403_FORBIDDEN)
        serializer.save(user=self.request.user)

    def get_queryset(self):
        if self.request.user.role == 'provider':
            return self.queryset.filter(user=self.request.user)
        category = self.request.query_params.get('category')
        if category:
            return self.queryset.filter(category=category)
        return self.queryset