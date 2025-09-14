from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import User, Student, Course, Enrollment
from .serializers import UserSerializer, StudentSerializer, CourseSerializer, EnrollmentSerializer
from django.contrib.auth.hashers import make_password
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from django.db import transaction

class RegisterView(APIView):
    def post(self, request):
        data = request.data.copy()
        data['password'] = make_password(data['password'])
        serializer = UserSerializer(data=data)
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            return Response({'token': token.key}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        try:
            user = User.objects.get(username=username)
            if user.password == make_password(password):
                token, _ = Token.objects.get_or_create(user=user)
                return Response({'token': token.key})
        except User.DoesNotExist:
            pass
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)

class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def get_queryset(self):
        if self.action == 'list_by_admin':
            return Course.objects.filter(created_by=self.request.user)
        return super().get_queryset()

    @action(detail=False, methods=['get'])
    def list_by_admin(self, request):
        courses = Course.objects.filter(created_by=request.user)
        serializer = self.get_serializer(courses, many=True)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        course = self.get_object()
        if course.created_by != request.user:
            return Response({'error': 'Not allowed'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        course_ids = self.request.data.get('course_ids', [])
        with transaction.atomic():
            student = serializer.save(created_by=self.request.user)
            for course_id in course_ids:
                course = Course.objects.get(id=course_id)
                if Enrollment.objects.filter(course=course).count() < course.capacity and not Enrollment.objects.filter(student=student, course=course).exists():
                    Enrollment.objects.create(student=student, course=course)

    def get_queryset(self):
        if self.action == 'list_by_admin':
            return Student.objects.filter(created_by=self.request.user)
        return super().get_queryset()

    @action(detail=False, methods=['get'])
    def list_by_admin(self, request):
        students = Student.objects.filter(created_by=request.user)
        serializer = self.get_serializer(students, many=True)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        student = self.get_object()
        if student.created_by != request.user:
            return Response({'error': 'Not allowed'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

class EnrollmentViewSet(viewsets.ModelViewSet):
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=['post'])
    def drop(self, request, pk=None):
        enrollment = self.get_object()
        enrollment.delete()
        return Response({'status': 'dropped'})