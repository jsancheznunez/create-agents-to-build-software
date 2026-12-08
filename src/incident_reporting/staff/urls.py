"""Staff sign-in and account routes (contract section 2.2)."""

from django.urls import path

from incident_reporting.staff import views_accounts, views_auth

app_name = "staff"

urlpatterns = [
    path("staff/", views_auth.staff_home, name="home"),
    path("staff/sign-in", views_auth.sign_in, name="sign_in"),
    path("staff/sign-out", views_auth.sign_out, name="sign_out"),
    path("staff/session/extend", views_auth.extend_session, name="extend"),
    path("staff/password", views_accounts.change_password, name="password"),
    path("staff/accounts", views_accounts.account_list, name="accounts"),
    path("staff/accounts/new", views_accounts.account_create, name="account_new"),
    path("staff/accounts/<int:id>", views_accounts.account_edit, name="account_edit"),
    path(
        "staff/accounts/<int:id>/deactivate",
        views_accounts.account_deactivate,
        name="account_deactivate",
    ),
    path(
        "staff/accounts/<int:id>/reactivate",
        views_accounts.account_reactivate,
        name="account_reactivate",
    ),
]
