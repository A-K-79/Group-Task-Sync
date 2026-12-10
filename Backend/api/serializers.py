from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Notification, Project, Subtask, Task


class SubtaskSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    createdBy = serializers.CharField(source='created_by_id', read_only=True)
    createdByName = serializers.CharField(source='created_by.first_name', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = Subtask
        fields = ['id', 'title', 'completed', 'createdBy', 'createdByName', 'createdAt']


class TaskSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    createdBy = serializers.CharField(source='created_by_id', read_only=True)
    completedBy = serializers.CharField(source='completed_by_id', read_only=True, allow_null=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    assignedTo = serializers.CharField(source='assigned_to_id', allow_null=True, required=False)
    assignedToName = serializers.CharField(source='assigned_to.first_name', read_only=True, allow_null=True)
    dueDate = serializers.DateTimeField(source='due_date', allow_null=True, required=False)
    subtasks = SubtaskSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'description',
            'completed',
            'createdBy',
            'completedBy',
            'createdAt',
            'assignedTo',
            'assignedToName',
            'dueDate',
            'priority',
            'subtasks',
        ]


class ProjectSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    adminId = serializers.CharField(source='admin_id', read_only=True)
    members = serializers.SerializerMethodField()
    memberDetails = serializers.SerializerMethodField()
    tasks = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id',
            'name',
            'description',
            'createdAt',
            'adminId',
            'members',
            'memberDetails',
            'tasks',
        ]

    def get_members(self, obj):
        return [str(member.id) for member in obj.members.all()]

    def get_memberDetails(self, obj):
        return [
            {'id': str(member.id), 'name': member.first_name, 'email': member.email}
            for member in obj.members.all()
        ]

    def get_tasks(self, obj):
        request = self.context.get('request')
        user = request.user if request else None
        all_tasks = obj.tasks.all()
        if user and obj.admin_id == user.id:
            visible_tasks = all_tasks
        elif user:
            visible_tasks = [t for t in all_tasks if t.assigned_to_id == user.id]
        else:
            visible_tasks = []
        return TaskSerializer(visible_tasks, many=True).data


class NotificationSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'message', 'createdAt', 'read']


class SignupSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)

    def validate_name(self, value):
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError('Name cannot be empty')
        return stripped

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists() or User.objects.filter(username__iexact=normalized).exists():
            raise serializers.ValidationError('Email already in use')
        return normalized

    def create(self, validated_data):
        email = validated_data['email']
        pwd_value = validated_data.get('password')
        user = User(
            username=email,
            email=email,
            first_name=validated_data['name'],
        )
        user.set_password(pwd_value)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()
