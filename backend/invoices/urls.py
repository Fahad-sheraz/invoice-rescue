from django.urls import path

from . import login, views

urlpatterns = [
    path("login/", login.LoginView.as_view()),
    path("logout/", login.logout_view),
    path("open-work/", views.open_work),
    path("imports/preview/", views.preview_import),
    path("imports/", views.ImportsView.as_view()),
    path("imports/<int:import_id>/", views.import_result),
    path("imports/<int:import_id>/errors/", views.download_error_report),
    path("conflicts/", views.conflict_list),
    path("conflicts/<int:conflict_id>/decision/", views.conflict_decision),
    path("needs-review/", views.review_list),
    path("invoices/<int:invoice_id>/fix/", views.review_fix),
    path("dashboard/", views.dashboard),
    path("invoices/", views.invoice_list),
    path("invoices/export/", views.export_invoices),
    path("changes/", views.change_list),
]
