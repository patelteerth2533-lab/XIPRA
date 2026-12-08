from django.urls import path
from .views import MySubscriptionView, PublicPlanListView, UpgradeSubscriptionView

urlpatterns = [
    path("plans/", PublicPlanListView.as_view(), name="subscription-plans"),
    path("me/", MySubscriptionView.as_view(), name="subscription-me"),
    path("upgrade/", UpgradeSubscriptionView.as_view(), name="subscription-upgrade"),
]
