from django.urls import path

from schools.views import SubjectListCreateView, SubjectDetailView, ClassRoomDetailView, \
    ClassRoomListCreateView, LessonListCreateView, LessonDetailView, HomeworkListCreateView, HomeworkDetailView, \
    HomeworkSubmissionListCreateView, HomeworkSubmissionDetailView, AttendanceListCreateView, AttendanceDetailView, \
    GradeDetailView, GradeListCreateView

urlpatterns = [
    path("class-rooms/", ClassRoomListCreateView.as_view()),
    path("class-rooms/<int:pk>/", ClassRoomDetailView.as_view()),

    path("subjects/", SubjectListCreateView.as_view()),
    path("subjects/<int:pk>/", SubjectDetailView.as_view()),

    path("lessons/", LessonListCreateView.as_view()),
    path("lessons/<int:pk>/", LessonDetailView.as_view()),

    path("homeworks/", HomeworkListCreateView.as_view()),
    path("homeworks/<int:pk>/", HomeworkDetailView.as_view()),
    path("homeworks/<int:pk>/submissions/", HomeworkDetailView.as_view()),

    path("homework-submissions/", HomeworkSubmissionListCreateView.as_view()),
    path("homework-submissions/<int:pk>/", HomeworkSubmissionDetailView.as_view()),

    path("grades/", GradeListCreateView.as_view()),
    path("grades/<int:pk>/", GradeDetailView.as_view()),

    path("attendances/", AttendanceListCreateView.as_view()),
    path("attendances/<int:pk>/", AttendanceDetailView.as_view()),
    path("attendances/bulk-create/", AttendanceListCreateView.as_view()),
]
