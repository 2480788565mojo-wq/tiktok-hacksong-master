import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from html import unescape
from urllib.parse import urlparse

import requests
import websockets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


try:
    import yt_dlp
except Exception:  # pragma: no cover
    yt_dlp = None

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover
    sync_playwright = None


class DouyinSummaryView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_url = (request.data.get('url') or '').strip()
        if not raw_url:
            return Response({'result': '请输入抖音视频链接'})

        url = self.extract_first_url(raw_url)
        if not url or not self.is_douyin_url(url):
            return Response({'result': '请输入有效的抖音链接'})

        try:
            timings = {}
            t_all_start = time.perf_counter()

            t = time.perf_counter()
            resolved_url = self.resolve_short_url(url)
            timings['resolve_short_url_ms'] = int((time.perf_counter() - t) * 1000)

            t = time.perf_counter()
            video_info = self.fetch_video_info(resolved_url)
            timings['fetch_video_info_ms'] = int((time.perf_counter() - t) * 1000)

            t = time.perf_counter()
            video_url = video_info.get('video_url') or self.extract_video_url_from_page(resolved_url)
            video_url = self.normalize_video_url(video_url, resolved_url)
            timings['extract_video_url_ms'] = int((time.perf_counter() - t) * 1000)
            if not video_url:
                raise ValueError('未解析到可下载的视频直链，当前仍是分享页或风控页')

            t = time.perf_counter()
            audio_path = self.download_audio(video_url)
            timings['download_audio_ms'] = int((time.perf_counter() - t) * 1000)

            t = time.perf_counter()
            transcript, asr_error = self.transcribe_audio(audio_path)
            timings['asr_transcribe_ms'] = int((time.perf_counter() - t) * 1000)

            t = time.perf_counter()
            summary = self.summarize_transcript(transcript)
            timings['llm_summary_ms'] = int((time.perf_counter() - t) * 1000)

            timings['total_ms'] = int((time.perf_counter() - t_all_start) * 1000)

            return Response({
                'result': 'success',
                'data': {
                    'url': resolved_url,
                    'video_url': video_url,
                    'transcript': transcript,
                    'source': 'audio_asr_llm',
                    'asr_error': asr_error,
                    'timings': timings,
                },
                'summary': summary,
            })
        except Exception as exc:
            return Response({'result': '解析失败', 'detail': str(exc)})

        summary = self.build_summary(video_info)
        return Response({
            'result': 'success',
            'data': video_info,
            'summary': summary,
        })

    def extract_first_url(self, text):
        text = (text or '').strip()
        if not text:
            return ''

        # 优先提取抖音短链/主站链接，避免文案里混入其它URL时误匹配
        douyin_match = re.search(r'https?://(?:v\.)?(?:www\.)?(?:douyin\.com|iesdouyin\.com)/[^\s]+', text, flags=re.IGNORECASE)
        if douyin_match:
            return douyin_match.group(0).strip().rstrip('，。),]}"')

        # 兜底：提取任意URL
        match = re.search(r'https?://[^\s]+', text)
        if match:
            return match.group(0).strip().rstrip('，。),]}"')
        return text

    def is_douyin_url(self, url):
        try:
            parsed = urlparse(url)
        except Exception:
            return False
        host = (parsed.netloc or '').lower()
        return 'douyin.com' in host or 'iesdouyin.com' in host or 'douyin' in url.lower()

    def _stealth_launch_args(self):
        """返回反检测的浏览器启动参数，降低被抖音识别为自动化工具的概率"""
        return [
            '--disable-blink-features=AutomationControlled',
            '--disable-features=IsolateOrigins,site-per-process',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-infobars',
            '--disable-dev-shm-usage',
            '--disable-web-security',
            '--disable-features=VizDisplayCompositor',
            '--disable-gpu',
        ]

    def _stealth_init_script(self):
        """注入到每个页面的 JS，隐藏常见的自动化检测痕迹"""
        return """
            // 隐藏 webdriver 标记
            Object.defineProperty(navigator, 'webdriver', { get: () => false });
            // 伪造 chrome 对象
            window.chrome = { runtime: {} };
            // 伪造权限查询（避免通过权限API检测）
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
            );
            // 覆盖 plugins 和 mimeTypes 长度检测
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
        """

    def get_browser_context(self, p):
        iphone = p.devices.get('iPhone 13') if hasattr(p, 'devices') else None
        context_kwargs = {
            'user_agent': (
                'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                'Mobile/15E148 Safari/604.1'
            ),
            'viewport': {'width': 390, 'height': 844},
            'locale': 'zh-CN',
        }
        if iphone:
            context_kwargs.update({
                'is_mobile': True,
                'has_touch': True,
                'device_scale_factor': iphone.get('device_scale_factor', 3),
            })

        browser = p.chromium.launch(
            headless=True,
            args=self._stealth_launch_args(),
        )
        context = browser.new_context(**context_kwargs)
        context.add_init_script(self._stealth_init_script())
        return context

    def resolve_short_url(self, url):
        # 方案1：yt-dlp 自带短链解析，最容易被抖音接受
        if yt_dlp:
            try:
                ydl_opts = {
                    'quiet': True,
                    'noplaylist': True,
                    'extract_flat': False,
                    'forceurl': True,
                    'simulate': True,
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    resolved = info.get('webpage_url') or info.get('url') or ''
                    if resolved and 'douyin.com' in resolved:
                        return resolved
            except Exception:
                pass

        # 方案2：Playwright 带反检测措施
        if sync_playwright:
            try:
                with sync_playwright() as p:
                    context = self.get_browser_context(p)
                    page = context.new_page()
                    page.goto(url, wait_until='domcontentloaded', timeout=15000)
                    page.wait_for_timeout(2000)
                    final_url = page.url
                    context.close()
                    if final_url and final_url != url and 'douyin.com' in final_url:
                        return final_url
            except Exception:
                pass

        # 方案3：HTTP 请求兜底
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                'Mobile/15E148 Safari/604.1'
            ),
            'Referer': 'https://www.douyin.com/',
            'Accept-Language': 'zh-CN,zh;q=0.9',
        }
        response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        response.raise_for_status()
        return response.url

    def fetch_video_info_via_ytdlp(self, url):
        """使用 yt-dlp 提取抖音视频元信息（不下载视频，仅获取元数据）。
        这是最可靠的方式，因为 yt-dlp 有专门的抖音 extractor 并定期更新反爬策略。
        返回 dict，失败则返回 None。"""
        if yt_dlp is None:
            return None
        try:
            ydl_opts = {
                'quiet': True,
                'noplaylist': True,
                'extract_flat': False,
                'simulate': True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if not info:
                    return None

                # 优先从 webpage_url 获取实际页面链接
                final_url = info.get('webpage_url') or info.get('url') or url

                return {
                    'url': final_url,
                    'title': info.get('title', ''),
                    'description': info.get('description', ''),
                    'image': info.get('thumbnail', ''),
                    'video_url': info.get('url') or '',  # 直链
                    'keywords': info.get('tags') or [],
                    'raw_preview': info.get('description', '')[:500],
                }
        except Exception:
            return None

    def fetch_video_info(self, url):
        # 方案1：优先使用 yt-dlp（最稳定的抖音提取方案）
        ytdlp_info = self.fetch_video_info_via_ytdlp(url)
        if ytdlp_info and (ytdlp_info.get('title') or ytdlp_info.get('description')):
            return ytdlp_info

        # 方案2：Playwright 带反检测措施
        html = ''
        final_url = url
        if sync_playwright:
            try:
                with sync_playwright() as p:
                    context = self.get_browser_context(p)
                    page = context.new_page()
                    page.goto(url, wait_until='domcontentloaded', timeout=15000)
                    page.wait_for_timeout(2000)
                    final_url = page.url
                    html = page.content()
                    context.close()
            except Exception:
                html = ''

        # 方案3：HTTP 请求兜底
        if not html:
            headers = {
                'User-Agent': (
                    'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                    'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                    'Mobile/15E148 Safari/604.1'
                ),
                'Referer': 'https://www.douyin.com/',
                'Accept-Language': 'zh-CN,zh;q=0.9',
            }
            response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            response.raise_for_status()
            final_url = response.url
            html = response.text

        def get_meta(*names):
            for name in names:
                pattern = rf'<meta[^>]+(?:property|name)=["\']{re.escape(name)}["\'][^>]+content=["\']([^"\']+)["\']'
                match = re.search(pattern, html, flags=re.IGNORECASE)
                if match:
                    return unescape(match.group(1).strip())
            return ''

        title = get_meta('og:title', 'twitter:title')
        description = get_meta('description', 'og:description', 'twitter:description')
        image = get_meta('og:image', 'twitter:image')
        video_url = self.extract_video_url_from_html(html)

        text = ' '.join(re.sub(r'<[^>]+>', ' ', unescape(html)).split())
        keywords = self.extract_keywords(title, description, text)

        return {
            'url': final_url,
            'title': title,
            'description': description,
            'image': image,
            'video_url': video_url,
            'keywords': keywords,
            'raw_preview': text[:500],
        }

    def extract_video_url_from_html(self, html):
        patterns = [
            r'<video[^>]+src=["\']([^"\']+)["\']',
            r'<source[^>]+src=["\']([^"\']+)["\']',
            r'"playAddr":"([^"]+)"',
            r'"play_addr":"([^"]+)"',
            r'"src":"([^"]+)"',
        ]
        for pattern in patterns:
            match = re.search(pattern, html, flags=re.IGNORECASE)
            if match:
                return unescape(match.group(1)).replace('\\u002F', '/').replace('\\/', '/')
        return ''

    def extract_video_url_from_page(self, url):
        # 优先用 yt-dlp 获取视频直链
        if yt_dlp:
            try:
                ydl_opts = {
                    'quiet': True,
                    'noplaylist': True,
                    'extract_flat': False,
                    'forceurl': True,
                    'simulate': True,
                    'format': 'worstaudio/bestaudio/best',
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    video_url = info.get('url') or ''
                    if video_url and 'http' in video_url:
                        return video_url
            except Exception:
                pass

        # Playwright 兜底：在页面中查找 <video> 元素
        if sync_playwright is None:
            return ''
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=self._stealth_launch_args(),
                )
                context = browser.new_context(
                    user_agent=(
                        'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                        'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                        'Mobile/15E148 Safari/604.1'
                    ),
                    viewport={'width': 390, 'height': 844},
                    locale='zh-CN',
                )
                context.add_init_script(self._stealth_init_script())
                page = context.new_page()
                page.goto(url, wait_until='domcontentloaded', timeout=30000)
                page.wait_for_timeout(3000)
                page.mouse.wheel(0, 800)
                page.wait_for_timeout(2000)

                candidates = []
                try:
                    video_count = page.locator('video').count()
                except Exception:
                    video_count = 0
                try:
                    source_count = page.locator('video source').count()
                except Exception:
                    source_count = 0

                if video_count:
                    candidates.append(page.locator('video').first.evaluate("el => el.currentSrc || el.src || ''"))
                if source_count:
                    candidates.append(page.locator('video source').first.evaluate("el => el.src || ''"))

                candidates.append(page.evaluate("""
                    () => {
                        const video = document.querySelector('video');
                        if (!video) return '';
                        return video.currentSrc || video.src || '';
                    }
                """))
                context.close()
                browser.close()
                for candidate in candidates:
                    if candidate and 'http' in candidate:
                        return candidate
        except Exception:
            return ''
        return ''

    def normalize_video_url(self, video_url, page_url):
        if not video_url:
            return ''
        video_url = unescape(video_url).replace('\\u002F', '/').replace('\\/', '/')
        if video_url.startswith('//'):
            parsed_page = urlparse(page_url)
            return f'{parsed_page.scheme}:{video_url}'
        if video_url.startswith('/'):
            parsed_page = urlparse(page_url)
            return f'{parsed_page.scheme}://{parsed_page.netloc}{video_url}'
        return video_url

    def is_invalid_page(self, info):
        title = (info.get('title') or '').strip()
        description = (info.get('description') or '').strip()
        preview = (info.get('raw_preview') or '').lower()
        if not title and not description and not info.get('video_url'):
            return True
        suspicious_tokens = ['function', 'return', 'var ', 'const ', 'document.', 'window.']
        suspicious_count = sum(token in preview for token in suspicious_tokens)
        if suspicious_count >= 2:
            return True
        return False

    def get_browser_cookies(self, url):
        if sync_playwright is None:
            return ''
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=self._stealth_launch_args(),
                )
                context = browser.new_context(
                    user_agent=(
                        'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                        'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                        'Mobile/15E148 Safari/604.1'
                    ),
                    viewport={'width': 390, 'height': 844},
                    locale='zh-CN',
                )
                context.add_init_script(self._stealth_init_script())
                page = context.new_page()
                page.goto(url, wait_until='domcontentloaded', timeout=30000)
                page.wait_for_timeout(3000)
                cookies = context.cookies()
                browser.close()
                return '; '.join(f"{cookie['name']}={cookie['value']}" for cookie in cookies)
        except Exception:
            return ''

    def download_audio(self, url):
        if yt_dlp is None:
            raise ImportError('未安装 yt-dlp，请先安装依赖')
        temp_dir = tempfile.mkdtemp(prefix='douyin_')
        outtmpl = os.path.join(temp_dir, 'audio.%(ext)s')
        cookie_header = self.get_browser_cookies(url)
        ffmpeg_bin = self.get_ffmpeg_bin()
        ffmpeg_dir = os.path.dirname(ffmpeg_bin)
        ydl_opts = {
            'outtmpl': outtmpl,
            # 仅下载低码率音频，不下载整段视频
            'format': 'worstaudio/bestaudio/best',
            'quiet': True,
            'noplaylist': True,
            'windowsfilenames': True,
            'restrictfilenames': True,
            # 显式告诉 yt-dlp ffmpeg/ffprobe 路径，避免系统 PATH 缺失
            'ffmpeg_location': ffmpeg_dir,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '9',
            }],
        }
        if cookie_header:
            ydl_opts['http_headers'] = {
                'Cookie': cookie_header,
                'User-Agent': (
                    'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
                    'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 '
                    'Mobile/15E148 Safari/604.1'
                ),
            }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(url, download=True)

        preferred = os.path.join(temp_dir, 'audio.mp3')
        if os.path.exists(preferred):
            return preferred

        for name in os.listdir(temp_dir):
            path = os.path.join(temp_dir, name)
            if os.path.isfile(path) and name.lower().endswith(('.mp3', '.m4a', '.webm', '.aac', '.wav')):
                return path

        raise ValueError('音频下载失败：未找到可用音频文件')

    def get_ffmpeg_bin(self):
        ffmpeg_bin = shutil.which('ffmpeg')
        if ffmpeg_bin:
            return ffmpeg_bin

        windows_default = r'D:\tools\ffmpeg\bin\ffmpeg.exe'
        if os.path.exists(windows_default):
            return windows_default

        raise FileNotFoundError('未找到 ffmpeg。请将 ffmpeg 加入 PATH，或确认 D:\\tools\\ffmpeg\\bin\\ffmpeg.exe 存在。')

    def extract_audio_mp3(self, video_path):
        output_path = os.path.splitext(video_path)[0] + '.mp3'
        ffmpeg_bin = self.get_ffmpeg_bin()
        cmd = [
            ffmpeg_bin,
            '-y',
            '-i', video_path,
            '-vn',
            '-acodec', 'libmp3lame',
            '-q:a', '2',
            output_path,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return output_path


    def transcribe_audio(self, mp3_path):
        api_key = os.getenv('API_KEY')
        wss_url = os.getenv('WSS_URL')
        if not api_key or not wss_url:
            return '', 'ASR配置缺失：API_KEY 或 WSS_URL 为空'

        pcm_path = self.convert_mp3_to_pcm(mp3_path)
        task_id = uuid.uuid4().hex
        try:
            text = asyncio.run(self.run_asr_tasks(pcm_path, task_id, api_key, wss_url))
            if not text.strip():
                return '', 'ASR未返回有效转写文本'
            return text, ''
        except Exception as exc:
            # ASR 网络抖动或握手超时时降级，但保留错误信息便于排查
            return '', f'ASR失败：{str(exc)}'

    def convert_mp3_to_pcm(self, mp3_path):
        pcm_path = os.path.splitext(mp3_path)[0] + '.pcm'
        ffmpeg_bin = self.get_ffmpeg_bin()
        cmd = [
            ffmpeg_bin,
            '-y',
            '-i', mp3_path,
            '-ac', '1',
            '-ar', '16000',
            '-f', 's16le',
            pcm_path,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return pcm_path

    async def asr_sender(self, audio_data, ws, task_id):
        # 提升发送吞吐，避免按“实时速度”慢速推流
        chunk = 12800
        for i in range(0, len(audio_data), chunk):
            await ws.send(audio_data[i: i + chunk])
        await ws.send(json.dumps({
            'header': {
                'action': 'finish-task',
                'task_id': task_id,
                'streaming': 'duplex',
            },
            'payload': {'input': {}},
        }))

    async def asr_receiver(self, ws):
        text = ''
        async for msg in ws:
            data = json.loads(msg)
            event = data['header']['event']
            if event == 'result-generated':
                output = data['payload']['output']
                if output.get('transcription', None) and output['transcription']['sentence_end']:
                    text += output['transcription']['text']
            elif event in ['task-finished', 'task-failed']:
                break
        return text

    async def run_asr_tasks(self, pcm_path, task_id, api_key, wss_url):
        headers = {'Authorization': f'Bearer {api_key}'}
        with open(pcm_path, 'rb') as f:
            audio_data = f.read()
        async with websockets.connect(
            wss_url,
            additional_headers=headers,
            open_timeout=12,
            close_timeout=8,
        ) as ws:
            await ws.send(json.dumps({
                'header': {
                    'streaming': 'duplex',
                    'task_id': task_id,
                    'action': 'run-task',
                },
                'payload': {
                    'model': 'paraformer-realtime-v2',
                    'parameters': {
                        'sample_rate': 16000,
                        'format': 'pcm',
                        'transcription_enabled': True,
                    },
                    'input': {},
                    'task': 'asr',
                    'task_group': 'audio',
                    'function': 'recognition',
                },
            }))
            async for msg in ws:
                if json.loads(msg)['header']['event'] == 'task-started':
                    break
            _, text = await asyncio.gather(
                self.asr_sender(audio_data, ws, task_id),
                self.asr_receiver(ws),
            )
            return text

    def summarize_transcript(self, transcript):
        if not transcript:
            return '未获取到可用音频转写内容，暂时无法生成摘要。'

        api_key = os.getenv('API_KEY')
        api_base = os.getenv('API_BASE', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        if not api_key:
            return f'音频转写内容：{transcript[:500]}'

        prompt = (
            '你是一个短视频内容总结助手。请基于用户提供的音频转写文本，输出简洁中文摘要。'
            '要求：\n'
            '1) 输出 3-5 条要点；\n'
            '2) 提炼主题、核心观点和关键结论；\n'
            '3) 避免编造，若信息不足要明确说明。\n\n'
            f'转写文本：\n{transcript[:6000]}'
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
                        {'role': 'system', 'content': '你擅长做中文信息提炼。'},
                        {'role': 'user', 'content': prompt},
                    ],
                    'temperature': 0.2,
                },
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data['choices'][0]['message']['content']
            return content.strip() if isinstance(content, str) else str(content)
        except Exception:
            return f'音频转写内容：{transcript[:500]}'

    def extract_keywords(self, title, description, text):
        source = ' '.join([title, description, text[:3000]])
        source = re.sub(r'\s+', ' ', source)
        candidates = re.findall(r'[\u4e00-\u9fffA-Za-z0-9]{2,}', source)
        freq = {}
        for word in candidates:
            if word.lower() in {'the', 'and', 'for', 'with', 'that', 'this', 'video', '抖音'}:
                continue
            freq[word] = freq.get(word, 0) + 1
        return [item[0] for item in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:8]]

    def build_summary(self, info):
        title = info.get('title') or '该视频'
        description = info.get('description') or '暂无简介'
        keywords = info.get('keywords') or []

        parts = [f'视频标题是：{title}。', f'简介或页面描述：{description}。']
        if keywords:
            parts.append(f'关键词：{"、".join(keywords)}。')
        parts.append('当前是基于视频页面公开信息生成的摘要。如果你后续接入字幕识别、音频转写或多模态模型，可以得到更准确的内容总结。')
        return ''.join(parts)
