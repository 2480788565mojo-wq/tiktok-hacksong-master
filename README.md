# AI 抖音学习教练

AI 抖音学习教练是一个面向短视频学习场景的智能应用。项目能够解析抖音知识类视频内容，自动提炼知识点，生成结构化学习计划，并结合 AI 教练进行持续陪伴式学习。

该项目适合用于毕业设计、课程设计或智能学习产品展示。

## 项目亮点

- 粘贴抖音视频链接即可自动生成学习计划
- 自动提炼视频内容中的核心知识点
- 输出知识总结、知识框架、重点难点
- 自动生成每日任务、阶段任务和必学重点
- 支持与 AI 学习教练一对一对话
- 支持任务完成打卡与学习进度跟踪
- 支持语音交互、角色创建与学习陪伴

## 核心功能

### 1. 抖音视频解析

用户输入抖音分享链接后，系统会解析视频内容，提取标题、简介，并尽可能获取视频音频进行识别。

### 2. AI 知识提炼

后端会调用大模型能力，对视频内容进行总结，生成结构化结果，包括：

- 学习主题
- 知识总结
- 知识框架
- 重点难点
- 学习任务清单

### 3. 学习计划生成

系统会根据视频内容自动生成学习计划，并拆分为三类任务：

- 每日任务
- 阶段性任务
- 必学重点

用户可以逐条完成任务并记录学习进度。

### 4. AI 学习教练陪伴

项目会为每个学习计划生成一个专属 AI 教练角色，用于：

- 讲解知识点
- 提醒学习任务
- 复盘学习内容
- 鼓励打卡和持续学习

### 5. 语音与实时交互

前端集成了语音输入、实时交互等能力，增强学习陪伴体验。

## 技术栈

### 后端

- Python
- Django
- Django REST Framework
- Requests
- LangChain 相关依赖
- 大模型 API 调用

### 前端

- Vue 3
- Vite
- Vue Router
- Pinia
- Axios
- Tailwind CSS
- DaisyUI
- `@microsoft/fetch-event-source`
- `@ricky0123/vad-web`
- Croppie

## 项目结构

```text
pythonProject/
├─ backend/        # Django 后端
├─ frontend/       # Vue 3 前端
├─ requirements.txt
└─ README.md
```

## 运行环境

建议环境：

- Python 3.10+
- Node.js 18+
- npm

## 后端配置与启动

进入后端目录并安装依赖：

```bash
pip install -r requirements.txt
```

配置后端环境变量文件：

```bash
backend/.env
```

常见需要配置的内容包括：

- 大模型 API Key
- API Base 地址
- 数据库连接信息
- 其他第三方服务配置

启动后端服务：

```bash
python manage.py migrate
python manage.py runserver
```

## 前端配置与启动

进入前端目录并安装依赖：

```bash
cd frontend
npm install
```

启动开发环境：

```bash
npm run dev
```

构建生产版本：

```bash
npm run build
```

预览构建结果：

```bash
npm run preview
```

## 使用流程

1. 打开前端页面并登录账号
2. 粘贴抖音知识类视频链接
3. 系统自动解析视频并生成学习计划
4. 查看知识总结、知识框架和任务列表
5. 与 AI 学习教练对话，持续完成学习任务
6. 完成任务后进行打卡和复盘

## 接口相关说明

前端接口配置通常位于以下文件：

- `frontend/src/js/config/config.js`
- `frontend/src/js/http/api.js`
- `frontend/src/js/http/streamApi.js`

如果后端地址或部署环境发生变化，需要同步修改这些配置。

## 提交到 Gitee 前建议

- 确认 `.env`、密钥、数据库密码等敏感信息未提交
- 确认 `node_modules`、`__pycache__`、虚拟环境目录已忽略
- 如果前端已经构建过，通常不建议提交构建产物
- 确认 README 中的启动命令与实际项目一致

## 项目说明

本项目定位为“AI 抖音学习教练”，核心目标是把短视频内容转化为可执行、可跟踪、可陪伴的学习过程，让用户从“刷视频”变成“学视频”。
