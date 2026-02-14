from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

from schools.choices import DifficultyChoices, StatusChoices, GradeTypeChoices, AttendanceStatusChoices
from users.models import Teacher, Student


class ClassRoom(models.Model):
    name = models.CharField(max_length=10)
    year = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.name} ({self.year})"

    class Meta:
        ordering = ['name']


class Subject(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='subjects')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']


class SubjectClassRoom(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='classrooms')
    classroom = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name='subjects')

    class Meta:
        unique_together = ('subject', 'classroom')

    def __str__(self):
        return f"{self.subject.name} - {self.classroom.name}"


class Lesson(models.Model):
    subject_classroom = models.ForeignKey(SubjectClassRoom, on_delete=models.CASCADE, related_name='lessons')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    topic = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_cancelled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-start_time']
        unique_together = ('subject_classroom', 'date', 'start_time')
        verbose_name = "Lesson"
        verbose_name_plural = "Lessons"

    def __str__(self):
        return f"{self.subject_classroom} - {self.date} {self.start_time}"


class Homework(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='homeworks', null=True, blank=True)
    subject_classroom = models.ForeignKey(SubjectClassRoom, on_delete=models.CASCADE, related_name='homeworks')
    title = models.CharField(max_length=255)
    description = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DifficultyChoices.choices, default=DifficultyChoices.MEDIUM)
    due_date = models.DateTimeField()
    max_grade = models.PositiveSmallIntegerField(default=100, validators=[MinValueValidator(1), MaxValueValidator(100)])
    allow_late_submission = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-due_date']
        verbose_name = "Homework"
        verbose_name_plural = "Homeworks"

    def __str__(self):
        return f"{self.title} - {self.subject_classroom}"


class HomeworkSubmission(models.Model):
    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='homework_submissions')
    status = models.CharField(max_length=10, choices=StatusChoices.choices, default=StatusChoices.PENDING)
    submitted_at = models.DateTimeField(null=True, blank=True)
    file = models.FileField(upload_to='homework_submissions/%Y/%m/%d/', null=True, blank=True)
    text_answer = models.TextField(blank=True)
    grade = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    teacher_comment = models.TextField(blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('homework', 'student')
        ordering = ['-submitted_at']
        verbose_name = "Homework Submission"
        verbose_name_plural = "Homework Submissions"

    def __str__(self):
        return f"{self.student} - {self.homework.title}"

    @property
    def is_late(self):
        if self.submitted_at and self.homework.due_date:
            return self.submitted_at > self.homework.due_date
        return False


class Grade(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='grades')
    subject_classroom = models.ForeignKey(SubjectClassRoom, on_delete=models.CASCADE, related_name='grades')
    lesson = models.ForeignKey(Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name='grades')
    homework_submission = models.OneToOneField(
        HomeworkSubmission,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='grade_record'
    )

    grade_type = models.CharField(max_length=20, choices=GradeTypeChoices.choices, default=GradeTypeChoices.HOMEWORK)
    value = models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    weight = models.DecimalField(max_digits=3, decimal_places=2, default=1.0)
    date = models.DateField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        verbose_name = "Grade"
        verbose_name_plural = "Grades"

    def __str__(self):
        return f"{self.student} - {self.subject_classroom.subject.name} - {self.value}"


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendances')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='attendances')
    status = models.CharField(max_length=10, choices=AttendanceStatusChoices.choices)
    note = models.TextField(blank=True)
    late_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'lesson')
        ordering = ['-lesson__date', '-lesson__start_time']
        verbose_name = "Attendance"
        verbose_name_plural = "Attendances"

    def __str__(self):
        return f"{self.student} - {self.lesson} - {self.status}"
