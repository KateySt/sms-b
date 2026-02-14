from django.db import models


class DifficultyChoices(models.TextChoices):
    EASY = 'easy', 'Easy'
    MEDIUM = 'medium', 'Medium'
    HARD = 'hard', 'Hard'


class StatusChoices(models.TextChoices):
    PENDING = 'pending', 'Pending'
    SUBMITTED = 'submitted', 'Submitted'
    GRADED = 'graded', 'Graded'
    LATE = 'late', 'Late'
    MISSING = 'missing', 'Missing'


class GradeTypeChoices(models.TextChoices):
    TEST = 'test', "Test",
    QUIZ = 'quiz', 'Quiz',
    EXAM = 'exam', "Exam",
    HOMEWORK = 'homework', "Homework",
    PARTICIPATION = 'participation', "Participation",
    PROJECT = 'project', "Project",
    OTHER = 'other', "Other"


class AttendanceStatusChoices(models.TextChoices):
    PRESENT = 'present', "Present"
    ABSENT = 'absent', "Absent"
    LATE = 'late', "Late"
    EXCUSED = 'excused', "Excused"