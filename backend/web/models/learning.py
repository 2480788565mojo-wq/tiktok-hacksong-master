from django.db import models
from django.utils.timezone import now, localtime

from web.models.user import UserProfile
from web.models.character import Character
from web.models.friend import Friend


class LearningPlan(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    video_url = models.CharField(max_length=500)
    knowledge_summary = models.TextField(max_length=10000)
    knowledge_framework = models.TextField(max_length=5000, blank=True, default='')
    key_difficulties = models.TextField(max_length=2000, blank=True, default='')
    coach_character = models.ForeignKey(Character, on_delete=models.SET_NULL, null=True)
    friend = models.ForeignKey(Friend, on_delete=models.SET_NULL, null=True)
    create_time = models.DateTimeField(default=now)

    def __str__(self):
        return f'{self.title} - {self.user.user.username} - {localtime(self.create_time).strftime("%Y-%m-%d %H:%M:%S")}'


class LearningTask(models.Model):
    CATEGORY_CHOICES = [
        ('daily', '每日任务'),
        ('stage', '阶段性任务'),
        ('priority', '必学重点'),
    ]

    plan = models.ForeignKey(LearningPlan, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=300)
    description = models.TextField(max_length=2000, blank=True, default='')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    order_number = models.IntegerField(default=0)
    is_completed = models.BooleanField(default=False)
    create_time = models.DateTimeField(default=now)

    def __str__(self):
        return f'[{self.get_category_display()}] {self.title} - {"✓" if self.is_completed else "○"}'
