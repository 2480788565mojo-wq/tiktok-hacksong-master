import asyncio
import base64
import json
import os
import threading
import uuid
from queue import Queue

import websockets
from django.http import StreamingHttpResponse
from langchain_core.messages import HumanMessage, BaseMessageChunk, SystemMessage, AIMessage
from rest_framework.renderers import BaseRenderer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from web.models.friend import Friend, Message, SystemPrompt
from web.models.character import Voice
from web.views.friend.message.chat.graph import ChatGraph
from web.views.friend.message.memory.update import update_memory


class SSERenderer(BaseRenderer):
    media_type = 'text/event-stream'
    format = 'txt'
    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data


def add_system_prompt(state, friend):
    msgs = state['messages']
    system_prompts = SystemPrompt.objects.filter(title='回复').order_by('order_number')
    prompt = ''
    for sp in system_prompts:
        prompt += sp.prompt
    prompt += f'\n【角色性格】\n{friend.character.profile}\n'
    prompt += f'【长期记忆】\n{friend.memory}\n'
    prompt += '\n【格式要求 — 必须遵守】回复中严禁使用任何 Markdown 格式。禁止使用：**加粗**、## 标题、### 子标题、*斜体*、`代码块`、- 列表符号、1. 编号列表等。请用纯文本自然表达，段落之间用空行分隔即可。\n'
    return {'messages': [SystemMessage(prompt)] + msgs}


def add_recent_messages(state, friend):
    msgs = state['messages']
    message_raw = list(Message.objects.filter(friend=friend).order_by('-id')[:10])
    message_raw.reverse()
    messages = []
    for m in message_raw:
        messages.append(HumanMessage(m.user_message))
        messages.append(AIMessage(m.output))
    return {'messages': msgs[:1] + messages + msgs[-1:]}


class MessageChatView(APIView):
    permission_classes = [IsAuthenticated]
    renderer_classes = [SSERenderer]
    def post(self, request):
        friend_id = request.data['friend_id']
        message = request.data['message'].strip()
        if not message:
            return Response({
                'result': '消息不能为空'
            })
        friends = Friend.objects.filter(pk=friend_id, me__user=request.user)
        if not friends.exists():
            return Response({
                'result': '好友不存在'
            })
        friend = friends.first()
        app = ChatGraph.create_app()

        inputs = {
            'messages': [HumanMessage(message)]
        }
        inputs = add_system_prompt(inputs, friend)
        inputs = add_recent_messages(inputs, friend)

        response = StreamingHttpResponse(
            self.event_stream(app, inputs, friend, message),
            content_type='text/event-stream',
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response


    async def run_tts_tasks(self, app, inputs, mq, voice_id):
        task_id = uuid.uuid4().hex
        api_key = os.getenv('API_KEY')
        wss_url = os.getenv('WSS_URL')
        headers = {"Authorization": f"Bearer {api_key}"}

        # LLM 先启动，不等待 TTS 连接
        tts_queue = asyncio.Queue()
        llm_done = asyncio.Event()

        async def llm_streamer():
            try:
                async for msg, metadata in app.astream(inputs, stream_mode="messages"):
                    if isinstance(msg, (BaseMessageChunk, AIMessage)):
                        if msg.content:
                            mq.put_nowait({'content': msg.content})
                            tts_queue.put_nowait(msg.content)
                        if hasattr(msg, 'usage_metadata') and msg.usage_metadata:
                            mq.put_nowait({'usage': msg.usage_metadata})
            finally:
                llm_done.set()
                tts_queue.put_nowait(None)

        async def tts_runner():
            try:
                async with websockets.connect(wss_url, additional_headers=headers, open_timeout=30) as ws:
                    await ws.send(json.dumps({
                        "header": {
                            "action": "run-task",
                            "task_id": task_id,
                            "streaming": "duplex"
                        },
                        "payload": {
                            "task_group": "audio",
                            "task": "tts",
                            "function": "SpeechSynthesizer",
                            "model": "cosyvoice-v3-flash",
                            "parameters": {
                                "text_type": "PlainText",
                                "voice": voice_id,
                                "format": "mp3",
                                "sample_rate": 22050,
                                "volume": 50,
                                "rate": 1.25,
                                "pitch": 1
                            },
                            "input": {}
                        }
                    }))
                    async for msg in ws:
                        if json.loads(msg)['header']['event'] == 'task-started':
                            break

                    # TTS 就绪，开始喂文本 + 收音频
                    async def tts_sender():
                        while True:
                            text = await tts_queue.get()
                            if text is None:
                                break
                            try:
                                await ws.send(json.dumps({
                                    "header": {
                                        "action": "continue-task",
                                        "task_id": task_id,
                                        "streaming": "duplex"
                                    },
                                    "payload": {
                                        "input": {
                                            "text": text,
                                        }
                                    }
                                }))
                            except Exception:
                                break
                        try:
                            await ws.send(json.dumps({
                                "header": {
                                    "action": "finish-task",
                                    "task_id": task_id,
                                    "streaming": "duplex"
                                },
                                "payload": {"input": {}}
                            }))
                        except Exception:
                            pass

                    async def tts_receiver():
                        async for msg in ws:
                            if isinstance(msg, bytes):
                                audio = base64.b64encode(msg).decode('utf-8')
                                mq.put_nowait({'audio': audio})
                            else:
                                data = json.loads(msg)
                                event = data['header']['event']
                                if event in ['task-finished', 'task-failed']:
                                    break

                    await asyncio.gather(tts_sender(), tts_receiver())
            except Exception as e:
                print(f"TTS连接失败: {e}，仅返回文本")
                # TTS 失败时清空 tts_queue 避免 LLM streamer 阻塞
                while True:
                    text = await tts_queue.get()
                    if text is None:
                        break

        # LLM streaming 和 TTS 并行启动
        await asyncio.gather(llm_streamer(), tts_runner())


    def work(self, app, inputs, mq, voice_id):
        try:
            asyncio.run(self.run_tts_tasks(app, inputs, mq, voice_id))
        finally:
            mq.put_nowait(None)


    def event_stream(self, app, inputs, friend, message):
        mq = Queue()
        voice = friend.character.voice
        if not voice:
            voice = Voice.objects.first()
        voice_id = voice.voice_id if voice else 'default'
        thread = threading.Thread(target=self.work, args=(app, inputs, mq, voice_id))
        thread.start()

        # 立即下发"思考中"提示，消除等待空白
        if friend.character.profile and '学习教练' in friend.character.profile:
            yield f"data: {json.dumps({'thinking': '教练正在思考中...'}, ensure_ascii=False)}\n\n"
        else:
            yield f"data: {json.dumps({'thinking': '正在思考中...'}, ensure_ascii=False)}\n\n"

        full_output = ''
        full_usage = {}
        while True:
            msg = mq.get()
            if not msg:
                break
            if msg.get('content', None):
                full_output += msg['content']
                yield f"data: {json.dumps({'content': msg['content']}, ensure_ascii=False)}\n\n"
            if msg.get('audio', None):
                yield f"data: {json.dumps({'audio': msg['audio']}, ensure_ascii=False)}\n\n"
            if msg.get('usage', None):
                full_usage = msg['usage']

        yield 'data: [DONE]\n\n'
        input_tokens = full_usage.get('input_tokens', 0)
        output_tokens = full_usage.get('output_tokens', 0)
        total_tokens = full_usage.get('total_tokens', 0)
        Message.objects.create(
            friend=friend,
            user_message=message[:500],
            input=json.dumps(
                [m.model_dump() for m in inputs['messages']],
                ensure_ascii=False,
            )[:10000],
            output=full_output[:500],
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )
        if Message.objects.filter(friend=friend).count() % 1 == 0:
            update_memory(friend)
