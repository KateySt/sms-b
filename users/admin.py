from django.contrib import admin

from users.models import User, Student, Teacher, Parent

admin.site.register([
    User,
    Student,
    Teacher,
    Parent
])