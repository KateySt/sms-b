from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import serializers

from schools.models import ClassRoom
from users.models import Student, Teacher, Parent

User = get_user_model()


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ("name",)


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    groups = GroupSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "groups",
        )

    def get_full_name(self, obj):
        return obj.full_name()


class BaseRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("email", "password", "first_name", "last_name")

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class StudentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Student
        fields = ("id", "user", "classroom")


class StudentRegisterSerializer(BaseRegisterSerializer):
    classroom_id = serializers.IntegerField()

    class Meta(BaseRegisterSerializer.Meta):
        fields = BaseRegisterSerializer.Meta.fields + ("classroom_id",)

    def create(self, validated_data):
        classroom_id = validated_data.pop("classroom_id")

        user = super().create(validated_data)

        group = Group.objects.get(name="student")
        user.groups.add(group)

        classroom = ClassRoom.objects.get(id=classroom_id)

        Student.objects.create(
            user=user,
            classroom=classroom,
        )

        return user


class TeacherSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Teacher
        fields = ("id", "user")


class TeacherRegisterSerializer(BaseRegisterSerializer):

    def create(self, validated_data):
        user = super().create(validated_data)

        group = Group.objects.get(name="teacher")
        user.groups.add(group)

        Teacher.objects.create(user=user)

        return user


class ParentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    children = StudentSerializer(many=True, read_only=True)

    class Meta:
        model = Parent
        fields = ("id", "user", "children")


class ParentRegisterSerializer(BaseRegisterSerializer):
    children_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
    )

    class Meta(BaseRegisterSerializer.Meta):
        fields = BaseRegisterSerializer.Meta.fields + ("children_ids",)

    def create(self, validated_data):
        children_ids = validated_data.pop("children_ids", [])

        user = super().create(validated_data)

        group = Group.objects.get(name="parent")
        user.groups.add(group)

        parent = Parent.objects.create(user=user)

        if children_ids:
            parent.children.set(
                Student.objects.filter(id__in=children_ids)
            )

        return user


class MeSerializer(serializers.Serializer):
    user = UserSerializer(source="*")
    role = serializers.SerializerMethodField()
    profile = serializers.SerializerMethodField()

    def get_role(self, obj):
        first_group = obj.groups.first()
        return first_group.name if first_group else None

    def get_profile(self, obj):
        if hasattr(obj, "student"):
            return StudentSerializer(obj.student, context=self.context).data

        if hasattr(obj, "teacher"):
            return TeacherSerializer(obj.teacher, context=self.context).data

        if hasattr(obj, "parent"):
            return ParentSerializer(obj.parent, context=self.context).data

        return None
