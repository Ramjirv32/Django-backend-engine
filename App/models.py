# App/models.py
from mongoengine import Document, StringField, EmailField, DateTimeField
from datetime import datetime
import hashlib
from django.db import models
class AdminUser(Document):
    username = StringField(required=True, unique=True)
    email = EmailField(required=True)
    password_hash = StringField(required=True)
    created_at = DateTimeField(default=datetime.utcnow)

    def set_password(self, raw_password):
        self.password_hash = hashlib.sha256(raw_password.encode()).hexdigest()
    
    def check_password(self, raw_password):
        return self.password_hash == hashlib.sha256(raw_password.encode()).hexdigest()

from django.db import models

class Question(models.Model):
    text = models.TextField()

    def __str__(self):
        return self.text[:50]


class Option(models.Model):
    question = models.ForeignKey(Question, related_name="options", on_delete=models.CASCADE)
    text = models.CharField(max_length=255)
    value = models.CharField(max_length=2)  
    # Example: "E", "I", "S", "N", "T", "F", "J", "P"

    def __str__(self):
        return f"{self.question.id} - {self.text}"


class UserAnswer(models.Model):
    session_id = models.CharField(max_length=255)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    option = models.ForeignKey(Option, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.session_id} - {self.option.value}"



class MBTIResult(models.Model):
    session_id = models.CharField(max_length=255)
    student_name = models.CharField(max_length=100, null=True, blank=True)
    mbti_type = models.CharField(max_length=4)
    scores = models.JSONField()  # Example: {"E":10, "I":7, "S":14, "N":8, ...}
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.session_id} - {self.mbti_type}"

from mongoengine import Document, StringField, EmailField, DateTimeField
from datetime import datetime
import hashlib

class StudentUser(Document):
    name = StringField(required=True)
    username = StringField(required=True, unique=True)
    email = EmailField(required=True, unique=True)
    password_hash = StringField(required=True)
    phone = StringField(required=True)
    city = StringField(required=True)
    country = StringField(required=True)
    created_at = DateTimeField(default=datetime.utcnow)

    def set_password(self, raw_password):
        self.password_hash = hashlib.sha256(raw_password.encode()).hexdigest()

    def check_password(self, raw_password):
        return self.password_hash == hashlib.sha256(raw_password.encode()).hexdigest()
