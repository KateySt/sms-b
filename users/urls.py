from django.urls import path

from users.views import LoginView, RegisterStudentView, RegisterTeacherView, RegisterParentView, RefreshTokenView, \
    StudentsView, TeachersView, ParentsView, MeView, LogoutView

urlpatterns = [
    path("register/student/", RegisterStudentView.as_view()),
    path("register/teacher/", RegisterTeacherView.as_view()),
    path("register/parent/", RegisterParentView.as_view()),
    path("login/", LoginView.as_view()),
    path("refresh/", RefreshTokenView.as_view()),
    path("me/", MeView.as_view()),
    path("logout/", LogoutView.as_view()),

    path("students/", StudentsView.as_view()),
    path("teachers/", TeachersView.as_view()),
    path("parents/", ParentsView.as_view()),
]
