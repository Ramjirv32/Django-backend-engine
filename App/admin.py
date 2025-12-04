from django.contrib import admin
from .models import Question, Option, UserAnswer

class OptionInline(admin.TabularInline):
    model = Option
    extra = 2

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [OptionInline]


admin.site.register(UserAnswer)
