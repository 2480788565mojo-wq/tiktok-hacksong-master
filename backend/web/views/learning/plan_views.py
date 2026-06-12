import json

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.learning import LearningPlan, LearningTask
from web.models.user import UserProfile


class GetPlansView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        me = UserProfile.objects.get(user=request.user)
        plans = LearningPlan.objects.filter(user=me).order_by('-create_time')
        data = []
        for p in plans:
            tasks = p.tasks.all().order_by('category', 'order_number')
            data.append({
                'id': p.id,
                'title': p.title,
                'knowledge_summary': p.knowledge_summary[:200],
                'friend_id': p.friend.id if p.friend else None,
                'create_time': p.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'task_count': tasks.count(),
                'completed_count': tasks.filter(is_completed=True).count(),
                'tasks': [
                    {
                        'id': t.id,
                        'title': t.title,
                        'description': t.description,
                        'category': t.category,
                        'category_display': t.get_category_display(),
                        'is_completed': t.is_completed,
                    }
                    for t in tasks
                ],
            })
        return Response({
            'result': 'success',
            'plans': data,
        })



class GetPlanView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plan_id = request.query_params.get('plan_id')
        if not plan_id:
            return Response({'result': 'error', 'detail': '缺少 plan_id'})

        me = UserProfile.objects.get(user=request.user)
        try:
            plan = LearningPlan.objects.get(id=plan_id, user=me)
        except LearningPlan.DoesNotExist:
            return Response({'result': 'error', 'detail': '学习计划不存在'})

        tasks = plan.tasks.all().order_by('category', 'order_number')
        return Response({
            'result': 'success',
            'plan': {
                'id': plan.id,
                'title': plan.title,
                'video_url': plan.video_url,
                'knowledge_summary': plan.knowledge_summary,
                'knowledge_framework': plan.knowledge_framework,
                'key_difficulties': json.loads(plan.key_difficulties) if plan.key_difficulties else [],
                'friend_id': plan.friend.id if plan.friend else None,
                'coach_character': {
                    'id': plan.coach_character.id if plan.coach_character else None,
                    'name': plan.coach_character.name if plan.coach_character else '',
                    'photo': plan.coach_character.photo.url if plan.coach_character and plan.coach_character.photo else '',
                    'background_image': plan.coach_character.background_image.url if plan.coach_character and plan.coach_character.background_image else '',
                } if plan.coach_character else None,
                'create_time': plan.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'tasks': [
                    {
                        'id': t.id,
                        'title': t.title,
                        'description': t.description,
                        'category': t.category,
                        'category_display': t.get_category_display(),
                        'order_number': t.order_number,
                        'is_completed': t.is_completed,
                    }
                    for t in tasks
                ],
            },
        })


class UpdateCoachView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        friend_id = request.data.get('friend_id')
        name = (request.data.get('name') or '').strip()
        voice_id = request.data.get('voice_id')
        photo = request.FILES.get('photo', None)
        background_image = request.FILES.get('background_image', None)

        if not friend_id:
            return Response({'result': 'error', 'detail': '缺少 friend_id'})

        try:
            plan = LearningPlan.objects.get(friend_id=friend_id, user__user=request.user)
        except LearningPlan.DoesNotExist:
            return Response({'result': 'error', 'detail': '教练不存在'})

        coach = plan.coach_character
        if not coach:
            return Response({'result': 'error', 'detail': '教练角色不存在'})

        if name:
            coach.name = name
        if voice_id:
            try:
                from web.models.character import Voice
                voice = Voice.objects.get(id=voice_id)
                coach.voice = voice
            except Exception:
                pass
        if photo:
            coach.photo = photo
        if background_image:
            coach.background_image = background_image
        coach.save()

        return Response({
            'result': 'success',
            'coach': {
                'id': coach.id,
                'name': coach.name,
                'photo': coach.photo.url if coach.photo else '',
                'background_image': coach.background_image.url if coach.background_image else '',
            },
        })


class UpdateTaskView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        task_id = request.data.get('task_id')
        is_completed = request.data.get('is_completed')

        if task_id is None:
            return Response({'result': 'error', 'detail': '缺少 task_id'})

        try:
            task = LearningTask.objects.select_related('plan__user').get(id=task_id)
        except LearningTask.DoesNotExist:
            return Response({'result': 'error', 'detail': '任务不存在'})

        if task.plan.user.user != request.user:
            return Response({'result': 'error', 'detail': '无权限修改此任务'})

        if is_completed is not None:
            task.is_completed = bool(is_completed)
        else:
            task.is_completed = not task.is_completed
        task.save()

        return Response({
            'result': 'success',
            'task': {
                'id': task.id,
                'is_completed': task.is_completed,
            },
        })
