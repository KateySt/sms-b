from django.utils import timezone
from rest_framework import serializers

from schools.models import (
    ClassRoom, Subject, SubjectClassRoom, Lesson,
    Homework, HomeworkSubmission, Grade, Attendance
)
from users.models import Student


class ClassRoomSerializer(serializers.ModelSerializer):
    students_count = serializers.SerializerMethodField()

    class Meta:
        model = ClassRoom
        fields = ("id", "name", "year", "students_count")

    def get_students_count(self, obj):
        return Student.objects.filter(classroom=obj).count()


class ClassRoomMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassRoom
        fields = ("id", "name")


class ClassRoomCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassRoom
        fields = ("id", "name", "year")

    def validate_name(self, value):
        instance = self.instance
        if instance:
            if ClassRoom.objects.exclude(pk=instance.pk).filter(name=value).exists():
                raise serializers.ValidationError("Class with this name already exists.")
        else:
            if ClassRoom.objects.filter(name=value).exists():
                raise serializers.ValidationError("Class with this name already exists.")
        return value

    def validate_year(self, value):
        from datetime import datetime
        current_year = datetime.now().year
        if value < 2000 or value > current_year + 10:
            raise serializers.ValidationError(f"Year must be between 2000 and {current_year + 10}.")
        return value


class SubjectClassRoomSerializer(serializers.ModelSerializer):
    classroom = ClassRoomSerializer(read_only=True)
    classroom_id = serializers.IntegerField(write_only=True)
    students_count = serializers.SerializerMethodField()

    class Meta:
        model = SubjectClassRoom
        fields = ("id", "classroom", "classroom_id", "students_count")

    def get_students_count(self, obj):
        return Student.objects.filter(classroom=obj.classroom).count()


class SubjectSerializer(serializers.ModelSerializer):
    classrooms = SubjectClassRoomSerializer(many=True, read_only=True)
    classroom_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    teacher_name = serializers.CharField(source='teacher.user.full_name', read_only=True)
    total_students = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = (
            "id",
            "name",
            "description",
            "teacher",
            "teacher_name",
            "classrooms",
            "classroom_ids",
            "total_students",
            "created_at",
            "updated_at"
        )
        read_only_fields = ("teacher", "created_at", "updated_at")

    def get_total_students(self, obj):
        classroom_ids = obj.classrooms.values_list('classroom_id', flat=True)
        return Student.objects.filter(classroom_id__in=classroom_ids).count()

    def create(self, validated_data):
        classroom_ids = validated_data.pop('classroom_ids', [])
        subject = Subject.objects.create(**validated_data)

        for classroom_id in classroom_ids:
            SubjectClassRoom.objects.create(
                subject=subject,
                classroom_id=classroom_id
            )

        return subject

    def update(self, instance, validated_data):
        classroom_ids = validated_data.pop('classroom_ids', None)

        instance.name = validated_data.get('name', instance.name)
        instance.description = validated_data.get('description', instance.description)
        instance.save()

        if classroom_ids is not None:
            instance.classrooms.all().delete()

            for classroom_id in classroom_ids:
                SubjectClassRoom.objects.create(
                    subject=instance,
                    classroom_id=classroom_id
                )

        return instance


class LessonSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject_classroom.subject.name', read_only=True)
    classroom_name = serializers.CharField(source='subject_classroom.classroom.name', read_only=True)
    teacher_name = serializers.CharField(source='subject_classroom.subject.teacher.user.full_name', read_only=True)
    attendance_count = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = (
            'id', 'subject_classroom', 'subject_name', 'classroom_name', 'teacher_name',
            'date', 'start_time', 'end_time', 'topic', 'description',
            'is_cancelled', 'attendance_count', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')

    def get_attendance_count(self, obj):
        return obj.attendances.count()


class LessonCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = (
            'id', 'subject_classroom', 'date', 'start_time', 'end_time',
            'topic', 'description', 'is_cancelled'
        )

    def validate(self, data):
        if data['start_time'] >= data['end_time']:
            raise serializers.ValidationError("End time must be after start time.")
        return data


class HomeworkSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject_classroom.subject.name', read_only=True)
    classroom_name = serializers.CharField(source='subject_classroom.classroom.name', read_only=True)
    teacher_name = serializers.CharField(source='subject_classroom.subject.teacher.user.full_name', read_only=True)
    lesson_topic = serializers.CharField(source='lesson.topic', read_only=True, allow_null=True)
    submissions_count = serializers.SerializerMethodField()
    graded_count = serializers.SerializerMethodField()

    class Meta:
        model = Homework
        fields = (
            'id', 'lesson', 'subject_classroom', 'subject_name', 'classroom_name',
            'teacher_name', 'lesson_topic', 'title', 'description', 'difficulty',
            'due_date', 'max_grade', 'allow_late_submission', 'submissions_count',
            'graded_count', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')

    def get_submissions_count(self, obj):
        return obj.submissions.filter(status__in=['submitted', 'graded', 'late']).count()

    def get_graded_count(self, obj):
        return obj.submissions.filter(status='graded').count()


class HomeworkCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Homework
        fields = (
            'id', 'lesson', 'subject_classroom', 'title', 'description',
            'difficulty', 'due_date', 'max_grade', 'allow_late_submission'
        )

    def validate_due_date(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("Due date cannot be in the past.")
        return value


class StudentMinimalSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    classroom_name = serializers.CharField(source='classroom.name', read_only=True)

    class Meta:
        model = Student
        fields = ('id', 'full_name', 'classroom_name')


class HomeworkSubmissionSerializer(serializers.ModelSerializer):
    student = StudentMinimalSerializer(read_only=True)
    homework_title = serializers.CharField(source='homework.title', read_only=True)
    is_late = serializers.BooleanField(read_only=True)

    class Meta:
        model = HomeworkSubmission
        fields = (
            'id', 'homework', 'student', 'homework_title', 'status',
            'submitted_at', 'file', 'text_answer', 'grade', 'teacher_comment',
            'graded_at', 'is_late', 'created_at', 'updated_at'
        )
        read_only_fields = ('submitted_at', 'graded_at', 'created_at', 'updated_at')


class HomeworkSubmissionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = HomeworkSubmission
        fields = ('id', 'homework', 'file', 'text_answer')

    def create(self, validated_data):
        validated_data['status'] = 'submitted'
        validated_data['submitted_at'] = timezone.now()
        return super().create(validated_data)


class HomeworkSubmissionGradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = HomeworkSubmission
        fields = ('grade', 'teacher_comment')

    def update(self, instance, validated_data):
        instance.grade = validated_data.get('grade', instance.grade)
        instance.teacher_comment = validated_data.get('teacher_comment', instance.teacher_comment)
        instance.status = 'graded'
        instance.graded_at = timezone.now()
        instance.save()
        return instance


class GradeSerializer(serializers.ModelSerializer):
    student = StudentMinimalSerializer(read_only=True)
    subject_name = serializers.CharField(source='subject_classroom.subject.name', read_only=True)
    classroom_name = serializers.CharField(source='subject_classroom.classroom.name', read_only=True)
    lesson_topic = serializers.CharField(source='lesson.topic', read_only=True, allow_null=True)

    class Meta:
        model = Grade
        fields = (
            'id', 'student', 'subject_classroom', 'subject_name', 'classroom_name',
            'lesson', 'lesson_topic', 'homework_submission', 'grade_type', 'value',
            'weight', 'date', 'comment', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')


class GradeCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = (
            'id', 'student', 'subject_classroom', 'lesson', 'homework_submission',
            'grade_type', 'value', 'weight', 'date', 'comment'
        )

    def validate(self, data):
        student = data.get('student')
        subject_classroom = data.get('subject_classroom')

        if student.classroom != subject_classroom.classroom:
            raise serializers.ValidationError(
                "Student does not belong to this subject's classroom."
            )

        return data


class AttendanceSerializer(serializers.ModelSerializer):
    student = StudentMinimalSerializer(read_only=True)
    lesson_topic = serializers.CharField(source='lesson.topic', read_only=True)
    lesson_date = serializers.DateField(source='lesson.date', read_only=True)
    subject_name = serializers.CharField(source='lesson.subject_classroom.subject.name', read_only=True)

    class Meta:
        model = Attendance
        fields = (
            'id', 'student', 'lesson', 'lesson_topic', 'lesson_date',
            'subject_name', 'status', 'note', 'late_minutes',
            'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')


class AttendanceCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ('id', 'student', 'lesson', 'status', 'note', 'late_minutes')

    def validate(self, data):
        student = data.get('student')
        lesson = data.get('lesson')

        if student.classroom != lesson.subject_classroom.classroom:
            raise serializers.ValidationError(
                "Student does not belong to this lesson's classroom."
            )

        if data.get('status') == 'late' and not data.get('late_minutes'):
            raise serializers.ValidationError(
                "Late minutes must be specified for late status."
            )

        return data


class AttendanceBulkCreateSerializer(serializers.Serializer):
    lesson = serializers.PrimaryKeyRelatedField(queryset=Lesson.objects.all())
    attendances = serializers.ListField(
        child=serializers.DictField()
    )

    def create(self, validated_data):
        lesson = validated_data['lesson']
        attendances_data = validated_data['attendances']

        created_attendances = []
        for att_data in attendances_data:
            attendance, created = Attendance.objects.update_or_create(
                student_id=att_data['student_id'],
                lesson=lesson,
                defaults={
                    'status': att_data['status'],
                    'note': att_data.get('note', ''),
                    'late_minutes': att_data.get('late_minutes')
                }
            )
            created_attendances.append(attendance)

        return created_attendances
