from rest_framework import serializers
from .models import User, Student, Course, Enrollment

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'password', 'is_admin', 'date_joined']
        extra_kwargs = {'password': {'write_only': True}}

class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id', 'name', 'email', 'created_by']

class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ['id', 'title', 'code', 'capacity', 'created_by']

class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'course', 'enrolled_at']

    def validate(self, data):
        course = data['course']
        student = data['student']
        if Enrollment.objects.filter(student=student, course=course).exists():
            raise serializers.ValidationError('Student already enrolled in this course')
        if Enrollment.objects.filter(course=course).count() >= course.capacity:
            raise serializers.ValidationError('Course capacity exceeded')
        return data