from django.urls import path
from .views import AvatarUploadView, ChangePasswordView, ProfileSkillsView, ProfileView

urlpatterns = [
    path("", ProfileView.as_view(), name="profile-detail"),
    path("avatar/", AvatarUploadView.as_view(), name="profile-avatar"),
    path("skills/", ProfileSkillsView.as_view(), name="profile-skills"),
    path("change-password/", ChangePasswordView.as_view(), name="profile-change-password"),
]
