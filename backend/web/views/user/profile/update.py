from django.contrib.auth.models import User
from django.utils.timezone import now
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from web.models.user import UserProfile
from web.views.utils.photo import remove_old_photo


class UpdateUserProfile(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        try:
            user = request.user
            user_profile, created = UserProfile.objects.get_or_create(user=user)
            username = request.data.get('username', '').strip()
            profile = request.data.get('profile', '').strip()[:500]
            photo = request.FILES.get('photo', None)

            if not username:
                return Response({'error': '用户名不能为空'}, status=status.HTTP_400_BAD_REQUEST)

            if not profile:
                return Response({'error': '简介不能为空'}, status=status.HTTP_400_BAD_REQUEST)

            if username != user.username and User.objects.filter(username=username).exists():
                return Response({
                    'result': '用户名已存在'
                })
            if photo:
                remove_old_photo(user_profile.photo)
                user_profile.photo = photo
            user_profile.profile = profile
            user_profile.update_time = now()
            user_profile.save()
            user.username = username
            user.save()
            return Response({
                'result': 'success',
                'user_id': user.id,
                'username': user.username,
                'profile': user_profile.profile,
                'photo': user_profile.photo.url,
            })

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            return Response({
                'result': 'error',
            })
