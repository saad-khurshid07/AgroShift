from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError("Email is required.")
        user = self.model(email=email.strip().lower(), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **fields):
        fields.update(is_staff=True, is_superuser=True)
        return self.create_user(email, password, **fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    locale = models.CharField(max_length=3, choices=[("en", "English"), ("ur", "Urdu"), ("pa", "Punjabi"), ("sd", "Sindhi"), ("ps", "Pashto"), ("skr", "Saraiki"), ("bal", "Balochi")], default="en")
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()
