from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from accounts import views as auth
from climate import views as data
from records import views as records
from records.estimates import Estimates
from rotation.report import Report
from rotation import report_views as reports
from chat import views as chat
from coreui import views as ui
from farms import views as farm
from rotation import views as rotation

API = "api/v1/"
urlpatterns = [
    path(API + "fields/<uuid:pk>/records", records.Records.as_view()),
    path(API + "records/<uuid:pk>", records.Detail.as_view()),
    path(API + "fields/<uuid:pk>/record-summary", records.Summary.as_view()),
    path(API + "fields/<uuid:pk>/estimates", Estimates.as_view()),
    path(API + "fields/<uuid:pk>/market", records.Market.as_view()),
    path(API + "rotation-runs/<uuid:pk>/report.pdf", Report.as_view()),
    path(API + "chat/health", chat.Health.as_view()),
    path(API + "fields/<uuid:pk>/conversations", chat.Threads.as_view()),
    path(API + "conversations/<uuid:pk>", chat.Detail.as_view()),
    path(API + "conversations/<uuid:pk>/messages", chat.Send.as_view()),
    path(API + "schema", SpectacularAPIView.as_view(), name="api-schema"),
    path(API + "docs", SpectacularSwaggerView.as_view(url_name="api-schema")),
    path(API + "auth/csrf", auth.CsrfView.as_view()),
    path(API + "rotation-runs/<uuid:pk>/field-report", reports.FieldReport.as_view()),
    path(API + "rotation-runs/<uuid:pk>/shares", reports.Shares.as_view()),
    path(API + "report-shares/<uuid:pk>", reports.Revoke.as_view()),
    path(API + "shared-report", reports.ReadShare.as_view()),
    path(API + "auth/signup", auth.SessionEntry.as_view(signup=True)),
    path(API + "auth/login", auth.SessionEntry.as_view()),
    path(API + "auth/logout", auth.LogoutView.as_view()),
    path(API + "auth/me", auth.ProfileView.as_view()),
    path(API + "farms", farm.FarmList.as_view()),
    path(API + "farms/<uuid:pk>", farm.FarmDetail.as_view()),
    path(API + "farms/<uuid:farm_id>/fields", farm.FieldList.as_view()),
    path(API + "fields/<uuid:pk>", farm.FieldDetail.as_view()),
    path(API + "fields/<uuid:pk>/data", data.FieldData.as_view()),
    path(API + "fields/<uuid:pk>/data-jobs", data.FieldDataJobs.as_view()),
    path(API + "jobs/<uuid:pk>", data.JobDetail.as_view()),
    path(API + "fields/<uuid:pk>/rotation-runs", rotation.RunList.as_view()),
    path(API + "rotation-runs/<uuid:pk>", rotation.RunDetail.as_view()),
    path(API + "rotation-runs/<uuid:pk>/comparison", rotation.Comparison.as_view()),
    path(API + "rotation-runs/<uuid:pk>/what-if", rotation.WhatIf.as_view()),
    path(API + "fields/<uuid:pk>/alerts", rotation.FieldAlerts.as_view()),
    path(API + "alert-trees/<str:version>", rotation.AlertTrees.as_view()),
    path(API + "crops", ui.CatalogView.as_view()),
    path(API + "crops/<slug:slug>", ui.CropDetail.as_view()),
    path(API + "plan-templates", ui.TemplateView.as_view()),
    path(API + "search", ui.SearchView.as_view()),
    path(API + "fields/<uuid:pk>/dashboard", ui.DashboardView.as_view()),
    path(API + "fields/<uuid:pk>/saved-plans", ui.SavedPlans.as_view()),
    path(API + "saved-plans/<uuid:pk>", ui.SavedPlanDetail.as_view()),
    path(API + "fields/<uuid:pk>/alerts/<uuid:alert_id>/ack", ui.AcknowledgeAlert.as_view()),
    path(API + "fields/<uuid:pk>/water", ui.FieldWater.as_view()),
    path(API + "fields/<uuid:pk>/watering-events", ui.WaterEvents.as_view()),
    path(API + "fields/<uuid:pk>/irrigation", ui.IrrigationView.as_view()),
    path(API + "push-subscriptions", ui.PushSubscriptions.as_view()),
    path(API + "push-subscriptions/<uuid:pk>", ui.PushSubscriptionDetail.as_view()),
    path(API + "map-config", data.MapConfig.as_view()),
    path(API + "places", data.PlaceSearch.as_view()),
]
