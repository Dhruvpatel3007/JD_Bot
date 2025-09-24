from django.db import models

class JobDescription(models.Model):
    role = models.CharField(max_length=255)
    experience = models.CharField(max_length=100)
    requirements = models.TextField()
    generated_jd = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role} - {self.experience}"
