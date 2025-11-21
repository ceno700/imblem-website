from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .viewsets import (
    InvestmentViewSet,
    CreateCheckoutSessionView,
    stripe_webhook,
    RevenueReportViewSet,
    PayoutViewSet,
    InvestorPayoutViewSet,
)

router = DefaultRouter()
router.register('investments', InvestmentViewSet, basename='investment')
router.register('revenue-reports', RevenueReportViewSet, basename='revenue-report')
router.register('payouts', PayoutViewSet, basename='payout')
router.register('investor-payouts', InvestorPayoutViewSet, basename='investor-payout')

urlpatterns = [
    path(
        'investments/create-checkout-session/',
        CreateCheckoutSessionView.as_view(),
        name='create-checkout-session'
    ),
    path(
        'investments/stripe-webhook/',
        stripe_webhook,
        name='stripe-webhook'
    ),
] + router.urls
