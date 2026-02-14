from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.generics import (
    ListCreateAPIView, RetrieveUpdateDestroyAPIView
)
from rest_framework.response import Response

from schools.models import (
    ClassRoom, Subject, Lesson, Homework,
    HomeworkSubmission, Grade, Attendance
)
from sms.views import Pagination
from schools.serializers import (
    ClassRoomSerializer, ClassRoomCreateUpdateSerializer,
    SubjectSerializer, LessonSerializer, LessonCreateUpdateSerializer,
    HomeworkSerializer, HomeworkCreateUpdateSerializer,
    HomeworkSubmissionSerializer, HomeworkSubmissionCreateSerializer,
    HomeworkSubmissionGradeSerializer, GradeSerializer,
    GradeCreateUpdateSerializer, AttendanceSerializer,
    AttendanceCreateUpdateSerializer, AttendanceBulkCreateSerializer
)


class ClassRoomListCreateView(ListCreateAPIView):
    queryset = ClassRoom.objects.all()
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'year']
    ordering = ['name']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ClassRoomCreateUpdateSerializer
        return ClassRoomSerializer


class ClassRoomDetailView(RetrieveUpdateDestroyAPIView):
    queryset = ClassRoom.objects.all()

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ClassRoomCreateUpdateSerializer
        return ClassRoomSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        students_count = instance.students.count()
        if students_count > 0:
            return Response(
                {"error": f"Cannot delete class with {students_count} students. Please reassign students first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        subjects_count = instance.subjects.count()
        if subjects_count > 0:
            return Response(
                {"error": f"Cannot delete class with {subjects_count} subjects. Please remove subjects first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        return super().destroy(request, *args, **kwargs)


class SubjectListCreateView(ListCreateAPIView):
    serializer_class = SubjectSerializer
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        return Subject.objects.filter(
            teacher=self.request.user.teacher
        ).prefetch_related('classrooms__classroom')

    def perform_create(self, serializer):
        serializer.save(teacher=self.request.user.teacher)


class SubjectDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = SubjectSerializer

    def get_queryset(self):
        return Subject.objects.filter(
            teacher=self.request.user.teacher
        ).prefetch_related('classrooms__classroom')


class LessonListCreateView(ListCreateAPIView):
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['topic', 'description']
    ordering_fields = ['date', 'start_time']
    ordering = ['-date', '-start_time']
    filterset_fields = ['subject_classroom', 'is_cancelled', 'date']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return LessonCreateUpdateSerializer
        return LessonSerializer

    def get_queryset(self):
        return Lesson.objects.filter(
            subject_classroom__subject__teacher=self.request.user.teacher
        ).select_related(
            'subject_classroom__subject',
            'subject_classroom__classroom'
        )


class LessonDetailView(RetrieveUpdateDestroyAPIView):

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return LessonCreateUpdateSerializer
        return LessonSerializer

    def get_queryset(self):
        return Lesson.objects.filter(
            subject_classroom__subject__teacher=self.request.user.teacher
        ).select_related(
            'subject_classroom__subject',
            'subject_classroom__classroom'
        )


class HomeworkListCreateView(ListCreateAPIView):
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['due_date', 'created_at']
    ordering = ['-due_date']
    filterset_fields = ['subject_classroom', 'difficulty', 'lesson']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return HomeworkCreateUpdateSerializer
        return HomeworkSerializer

    def get_queryset(self):
        return Homework.objects.filter(
            subject_classroom__subject__teacher=self.request.user.teacher
        ).select_related(
            'subject_classroom__subject',
            'subject_classroom__classroom',
            'lesson'
        )


class HomeworkDetailView(RetrieveUpdateDestroyAPIView):

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return HomeworkCreateUpdateSerializer
        return HomeworkSerializer

    def get_queryset(self):
        return Homework.objects.filter(
            subject_classroom__subject__teacher=self.request.user.teacher
        ).select_related(
            'subject_classroom__subject',
            'subject_classroom__classroom',
            'lesson'
        )

    @action(detail=True, methods=['get'])
    def submissions(self, request, pk=None):
        homework = self.get_object()
        submissions = homework.submissions.all().select_related('student__user', 'student__classroom')
        serializer = HomeworkSubmissionSerializer(submissions, many=True)
        return Response(serializer.data)


class HomeworkSubmissionListCreateView(ListCreateAPIView):
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    ordering_fields = ['submitted_at', 'created_at']
    ordering = ['-submitted_at']
    filterset_fields = ['homework', 'student', 'status']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return HomeworkSubmissionCreateSerializer
        return HomeworkSubmissionSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return HomeworkSubmission.objects.filter(
                homework__subject_classroom__subject__teacher=user.teacher
            ).select_related('student__user', 'homework')

        if hasattr(user, 'student'):
            return HomeworkSubmission.objects.filter(
                student=user.student
            ).select_related('homework')

        return HomeworkSubmission.objects.none()

    def perform_create(self, serializer):
        serializer.save(student=self.request.user.student)


class HomeworkSubmissionDetailView(RetrieveUpdateDestroyAPIView):

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return HomeworkSubmissionGradeSerializer
        return HomeworkSubmissionSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return HomeworkSubmission.objects.filter(
                homework__subject_classroom__subject__teacher=user.teacher
            ).select_related('student__user', 'homework')

        if hasattr(user, 'student'):
            return HomeworkSubmission.objects.filter(
                student=user.student
            ).select_related('homework')

        return HomeworkSubmission.objects.none()


class GradeListCreateView(ListCreateAPIView):
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    ordering_fields = ['date', 'value', 'created_at']
    ordering = ['-date']
    filterset_fields = ['student', 'subject_classroom', 'grade_type', 'lesson']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return GradeCreateUpdateSerializer
        return GradeSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return Grade.objects.filter(
                subject_classroom__subject__teacher=user.teacher
            ).select_related(
                'student__user',
                'student__classroom',
                'subject_classroom__subject',
                'lesson'
            )

        if hasattr(user, 'student'):
            return Grade.objects.filter(
                student=user.student
            ).select_related(
                'subject_classroom__subject',
                'lesson'
            )

        if hasattr(user, 'parent'):
            return Grade.objects.filter(
                student__in=user.parent.children.all()
            ).select_related(
                'student__user',
                'subject_classroom__subject',
                'lesson'
            )

        return Grade.objects.none()


class GradeDetailView(RetrieveUpdateDestroyAPIView):

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return GradeCreateUpdateSerializer
        return GradeSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return Grade.objects.filter(
                subject_classroom__subject__teacher=user.teacher
            ).select_related('student__user', 'subject_classroom__subject', 'lesson')

        return Grade.objects.none()


class AttendanceListCreateView(ListCreateAPIView):
    pagination_class = Pagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    ordering_fields = ['lesson__date', 'created_at']
    ordering = ['-lesson__date']
    filterset_fields = ['student', 'lesson', 'status']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AttendanceCreateUpdateSerializer
        return AttendanceSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return Attendance.objects.filter(
                lesson__subject_classroom__subject__teacher=user.teacher
            ).select_related(
                'student__user',
                'student__classroom',
                'lesson__subject_classroom__subject'
            )

        if hasattr(user, 'student'):
            return Attendance.objects.filter(
                student=user.student
            ).select_related('lesson__subject_classroom__subject')

        if hasattr(user, 'parent'):
            return Attendance.objects.filter(
                student__in=user.parent.children.all()
            ).select_related(
                'student__user',
                'lesson__subject_classroom__subject'
            )

        return Attendance.objects.none()

    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        serializer = AttendanceBulkCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attendances = serializer.save()

        result_serializer = AttendanceSerializer(attendances, many=True)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)


class AttendanceDetailView(RetrieveUpdateDestroyAPIView):

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return AttendanceCreateUpdateSerializer
        return AttendanceSerializer

    def get_queryset(self):
        user = self.request.user

        if hasattr(user, 'teacher'):
            return Attendance.objects.filter(
                lesson__subject_classroom__subject__teacher=user.teacher
            ).select_related('student__user', 'lesson__subject_classroom__subject')

        return Attendance.objects.none()