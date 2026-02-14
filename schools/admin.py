from django.contrib import admin

from schools.models import ClassRoom, Subject, SubjectClassRoom

admin.site.register([
    ClassRoom,
    Subject,
    SubjectClassRoom
])
