from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from .serializers import ReviewSerializer
from .services import reviewService, ReviewException


class ReviewsView(mixins.RetrieveModelMixin, GenericViewSet):

    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return reviewService.get_customer_reviews(self.request.user)

    def create(self, request):
        appointment_id = request.data.get('appointment')
        rating = request.data.get('rating')
        comments = request.data.get('comments', '')

        if not appointment_id or not rating:
            return Response(
                {"error": "Both 'appointment' and 'rating' are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            review = reviewService.create_review(
                appointment_id=appointment_id,
                customer=request.user,
                rating=rating,
                comments=comments,
            )
        except ReviewException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(review)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['GET'])
    def my_reviews(self, request):
        """Returns all reviews written by the authenticated customer."""
        queryset = reviewService.get_customer_reviews(request.user)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['GET'])
    def barber_reviews(self, request):
        """Returns all reviews for a specific barber. Requires ?barber_id=<uuid>."""
        barber_id = request.query_params.get('barber_id')
        if not barber_id:
            return Response(
                {"error": "'barber_id' query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        queryset = reviewService.get_barber_reviews(barber_id)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
