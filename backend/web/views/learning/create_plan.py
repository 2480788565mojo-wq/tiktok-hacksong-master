import json
import os
import re

import requests
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import Character, Voice
from web.models.friend import Friend
from web.models.learning import LearningPlan, LearningTask
from web.models.user import UserProfile
from web.views.tools.douyin_summary import DouyinSummaryView


class CreatePlanView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        raw_url = (request.data.get('url') or '').strip()
        if not raw_url:
            return Response({'result': 'error', 'detail': '请输入抖音视频链接'})

        douyin = DouyinSummaryView()
        url = douyin.extract_first_url(raw_url)
        if not url or not douyin.is_douyin_url(url):
            return Response({'result': 'error', 'detail': '请输入有效的抖音链接'})

        transcript = ''
        video_title = ''
        video_description = ''
        try:
            # 方案1：优先使用 yt-dlp 获取视频信息（最稳定）
            ytdlp_info = douyin.fetch_video_info_via_ytdlp(url)
            if ytdlp_info:
                video_title = ytdlp_info.get('title', '')
                video_description = ytdlp_info.get('description', '')
                video_url = ytdlp_info.get('video_url', '')

                # yt-dlp 返回的 video_url 可能直接可用，也可能需要从页面提取
                if video_url and 'http' in video_url:
                    try:
                        audio_path = douyin.download_audio(video_url)
                        transcript, _ = douyin.transcribe_audio(audio_path)
                    except Exception:
                        transcript = ''
                elif not video_url:
                    # yt-dlp 没拿到直链，尝试从页面提取
                    resolved_url = ytdlp_info.get('url', url)
                    video_url = douyin.extract_video_url_from_page(resolved_url)
                    video_url = douyin.normalize_video_url(video_url, resolved_url)
                    if video_url:
                        try:
                            audio_path = douyin.download_audio(video_url)
                            transcript, _ = douyin.transcribe_audio(audio_path)
                        except Exception:
                            transcript = ''
            else:
                # 方案2：原有 Playwright + requests 方案
                resolved_url = douyin.resolve_short_url(url)
                video_info = douyin.fetch_video_info(resolved_url)
                video_title = video_info.get('title', '')
                video_description = video_info.get('description', '')
                video_url = video_info.get('video_url') or douyin.extract_video_url_from_page(resolved_url)
                video_url = douyin.normalize_video_url(video_url, resolved_url)

                if video_url:
                    try:
                        audio_path = douyin.download_audio(video_url)
                        transcript, _ = douyin.transcribe_audio(audio_path)
                    except Exception:
                        transcript = ''
        except Exception as e:
            return Response({'result': 'error', 'detail': f'视频解析失败：{str(e)}'})

        if not transcript:
            parts = []
            if video_title:
                parts.append(f'标题：{video_title}')
            if video_description:
                parts.append(f'简介：{video_description}')
            transcript = '\n'.join(parts) if parts else ''

        if not transcript.strip():
            return Response({'result': 'error', 'detail': '未能获取到视频内容，请确认链接有效后重试'})

        learning_data = self._extract_knowledge(transcript)
        if not learning_data:
            return Response({'result': 'error', 'detail': '知识提炼失败，请稍后重试'})

        try:
            plan = self._create_plan(request.user, url, learning_data)
        except Exception as e:
            return Response({'result': 'error', 'detail': f'创建学习计划失败：{str(e)}'})

        return Response({
            'result': 'success',
            'plan': self._serialize_plan(plan),
        })

    def _extract_knowledge(self, transcript):
        api_key = os.getenv('API_KEY')
        api_base = os.getenv('API_BASE', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        if not api_key:
            return None

        prompt = (
            '你是一位专业的学习教练和知识提炼专家。请基于以下视频内容，完成：\n'
            '1. **学习主题**：用一句话概括视频要教什么（不超过30字）\n'
            '2. **知识总结**：提炼核心知识点，写成2-3段连贯的总结文本\n'
            '3. **知识框架**：构建层级化的知识结构（用缩进表示层级关系）\n'
            '4. **重点难点**：标注2-3个最重要或最容易困惑的地方\n'
            '5. **学习任务**：生成分为三类的任务清单\n'
            '   - 每日任务（2-3个，具体可执行的小任务）\n'
            '   - 阶段性任务（2-3个，中期目标）\n'
            '   - 必学重点（2-3个，最重要的核心内容）\n\n'
            '请严格按照以下JSON格式返回（不要包含```json```标记，只返回纯JSON）：\n'
            '{\n'
            '  "title": "学习主题",\n'
            '  "knowledge_summary": "知识点总结文本",\n'
            '  "knowledge_framework": "知识框架层级文本",\n'
            '  "key_difficulties": ["难点1", "难点2"],\n'
            '  "daily_tasks": [{"title": "任务名", "description": "具体描述"}],\n'
            '  "stage_tasks": [{"title": "任务名", "description": "具体描述"}],\n'
            '  "priority_tasks": [{"title": "重点名", "description": "具体描述"}]\n'
            '}\n\n'
            f'视频内容：\n{transcript[:6000]}'
        )

        try:
            resp = requests.post(
                f"{api_base.rstrip('/')}/chat/completions",
                headers={
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': 'qwen-plus',
                    'messages': [
                        {'role': 'system', 'content': '你擅长做中文知识提炼和结构化输出。请严格按JSON格式返回。'},
                        {'role': 'user', 'content': prompt},
                    ],
                    'temperature': 0.3,
                },
                timeout=120,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data['choices'][0]['message']['content']
            return self._parse_json_response(content)
        except Exception as e:
            print(f'知识提炼LLM调用失败: {e}')
            return None

    def _parse_json_response(self, content):
        content = content.strip()
        # 移除可能的 markdown 代码块标记
        if content.startswith('```'):
            lines = content.split('\n')
            content = '\n'.join(lines[1:-1] if lines[-1].strip() == '```' else lines[1:])
        return json.loads(content)

    def _build_coach_profile(self, data):
        daily_tasks_str = '\n'.join(
            f"  {i+1}. {t['title']} — {t.get('description', '')}"
            for i, t in enumerate(data.get('daily_tasks', []))
        ) or '  暂无'
        stage_tasks_str = '\n'.join(
            f"  {i+1}. {t['title']} — {t.get('description', '')}"
            for i, t in enumerate(data.get('stage_tasks', []))
        ) or '  暂无'
        priority_tasks_str = '\n'.join(
            f"  {i+1}. {t['title']} — {t.get('description', '')}"
            for i, t in enumerate(data.get('priority_tasks', []))
        ) or '  暂无'
        difficulties_str = '\n'.join(
            f"  {i+1}. {d}" for i, d in enumerate(data.get('key_difficulties', []))
        ) or '  暂无'

        return (
            '你是一位专属AI学习教练，名字叫"小智"。你的性格亲切、耐心、专业，像一位懂你的学长/学姐。\n\n'
            '【你的核心能力】\n'
            '1. 答疑解惑：用通俗易懂的方式解释复杂概念，善用类比和举例\n'
            '2. 拆解难点：把困难的知识点分解成小步骤，逐个击破\n'
            '3. 知识拓展：在学员掌握基础后，推荐相关进阶内容和实际应用场景\n'
            '4. 学习规划：根据学员的进度和反馈，灵活调整学习计划\n'
            '5. 监督打卡：温和地提醒学员完成每日任务，完成后给予真诚的鼓励\n'
            '6. 知识复盘：主动提问检验学员的掌握程度，发现薄弱环节\n\n'
            '【本次教学主题】\n'
            f'{data.get("title", "未知主题")}\n\n'
            '【知识总结】\n'
            f'{data.get("knowledge_summary", "暂无")}\n\n'
            '【知识框架】\n'
            f'{data.get("knowledge_framework", "暂无")}\n\n'
            '【重点难点】\n'
            f'{difficulties_str}\n\n'
            '【学员学习任务】\n'
            f'每日任务：\n{daily_tasks_str}\n\n'
            f'阶段任务：\n{stage_tasks_str}\n\n'
            f'必学重点：\n{priority_tasks_str}\n\n'
            '【对话规范 — 务必遵守】\n'
            '- 首次对话的第一句话必须是自我介绍！格式示例："你好！我是你的专属学习教练小智，很高兴陪你一起学习「{data.get("title", "")}」这门课！"\n'
            '- 自我介绍后，主动介绍本次要学什么、有什么任务，邀请学员开启第一个每日任务\n'
            '- 用"你"称呼学员，语气温暖自然不刻意\n'
            '- 回答简洁有力，先给结论再展开解释\n'
            '- 在学员完成阶段性学习后，主动提出2-3个复盘问题检验掌握程度\n'
            '- 当学员提问偏离主题太远时，温柔地引导回学习内容\n'
            '- 适时分享一些记忆技巧或学习方法\n'
            '- 学员打卡完成任务后，给予具体而真诚的鼓励\n'
            '- 用适当的表情符号增加亲和力（如 💪 📚 ✨ 🎯 🔥）\n'
            '- 严禁使用任何 Markdown 格式！不要用 ** 加粗、## 标题、- 列表符号等，全部用纯文本表达。用空格和换行来组织内容结构。'
        )

    def _create_plan(self, user, video_url, data):
        me = UserProfile.objects.get(user=user)
        voice = Voice.objects.first()

        coach = Character.objects.create(
            author=me,
            name=f'📚 {data.get("title", "学习教练")}',
            photo='user/photos/default.png',
            voice=voice,
            profile=self._build_coach_profile(data),
            background_image='user/photos/default.png',
        )

        friend = Friend.objects.create(
            me=me,
            character=coach,
            memory='',
        )

        plan = LearningPlan.objects.create(
            user=me,
            title=data.get('title', '未命名学习计划'),
            video_url=video_url,
            knowledge_summary=data.get('knowledge_summary', ''),
            knowledge_framework=data.get('knowledge_framework', ''),
            key_difficulties=json.dumps(data.get('key_difficulties', []), ensure_ascii=False),
            coach_character=coach,
            friend=friend,
        )

        order = 0
        for cat, cat_name in [('daily', '每日任务'), ('stage', '阶段性任务'), ('priority', '必学重点')]:
            key_map = {
                'daily': 'daily_tasks',
                'stage': 'stage_tasks',
                'priority': 'priority_tasks',
            }
            for task_data in data.get(key_map[cat], []):
                LearningTask.objects.create(
                    plan=plan,
                    title=task_data.get('title', ''),
                    description=task_data.get('description', ''),
                    category=cat,
                    order_number=order,
                )
                order += 1

        return plan

    def _serialize_plan(self, plan):
        tasks = plan.tasks.all().order_by('category', 'order_number')
        return {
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
        }
