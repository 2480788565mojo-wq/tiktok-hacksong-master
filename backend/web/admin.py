from django.contrib import admin
from web.models.user import UserProfile
from web.models.character import Character, Voice
from web.models.friend import Friend, Message, SystemPrompt
from web.models.learning import LearningPlan, LearningTask


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    raw_id_fields = ('user',)  #逗号千万不要删！！！！


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    raw_id_fields = ('author', 'voice')


admin.site.register(Voice)


@admin.register(Friend)
class FriendAdmin(admin.ModelAdmin):
    raw_id_fields = ('me', 'character',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    raw_id_fields = ('friend',)


admin.site.register(SystemPrompt)


@admin.register(LearningPlan)
class LearningPlanAdmin(admin.ModelAdmin):
    raw_id_fields = ('user', 'coach_character', 'friend')


@admin.register(LearningTask)
class LearningTaskAdmin(admin.ModelAdmin):
    raw_id_fields = ('plan',)
