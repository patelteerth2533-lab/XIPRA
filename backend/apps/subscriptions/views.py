from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Payment, SubscriptionPlan
from .serializers import PaymentSerializer, SubscriptionPlanSerializer
from .services import get_user_subscription_summary, initiate_subscription_checkout


class PublicPlanListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = SubscriptionPlanSerializer
    pagination_class = None
    queryset = SubscriptionPlan.objects.filter(is_active=True)


class MySubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = get_user_subscription_summary(request.user)
        payments = PaymentSerializer(
            Payment.objects.filter(user=request.user).select_related("subscription__plan")[:20], many=True
        ).data
        return Response({"subscription": summary, "payments": payments})


class UpgradeSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        plan_id = request.data.get("plan_id")
        billing_cycle = request.data.get("billing_cycle", "MONTHLY")
        if billing_cycle not in ("MONTHLY", "YEARLY"):
            return Response(
                {"error": {"code": "INVALID_CYCLE", "message": "billing_cycle must be MONTHLY or YEARLY.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        plan = SubscriptionPlan.objects.filter(id=plan_id, is_active=True).first()
        if not plan:
            return Response(
                {"error": {"code": "PLAN_NOT_FOUND", "message": "Subscription plan not found.", "details": {}}},
                status=status.HTTP_404_NOT_FOUND,
            )
        payment = initiate_subscription_checkout(request.user, plan, billing_cycle=billing_cycle)
        if payment.status == "SUCCEEDED":
            msg = f"Switched to {plan.name}."
            code = status.HTTP_200_OK
        else:
            msg = (
                f"Upgrade request for {plan.name} recorded as PENDING payment confirmation. "
                "Complete checkout via the configured payment gateway or contact an administrator to activate."
            )
            code = status.HTTP_202_ACCEPTED
        return Response(
            {
                "message": msg,
                "payment": PaymentSerializer(payment).data,
                "subscription": get_user_subscription_summary(request.user),
            },
            status=code,
        )
