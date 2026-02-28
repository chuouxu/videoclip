# ✂️ XClip - 智能视频切片工具

一个 Web 端的 AI 驱动视频切片工具，支持自动语音转写、智能切割、标题生成、封面制作和 BGM 混合。

## 功能流程

1. **上传视频** - 支持 MP4、AVI、MOV、MKV、WAV 等格式
2. **ASR 语音转写** - 使用阿里云智能语音交互将语音转为句级文本
3. **AI 智能切割** - 基于 AntChat (DeepSeek-V3) 语义自动将长视频切割为 ~1 分钟的短片段
4. **标题生成** - AntChat AI 自动为每个片段生成吸引人的标题
5. **封面制作** - 自动截取关键帧并叠加标题文字
6. **BGM 混合** - 可选上传背景音乐，自动混入视频
7. **批量导出** - 选择片段后一键导出 ZIP 压缩包

## 技术栈

- **前端**: React + TypeScript + Vite + Ant Design
- **后端**: Python FastAPI
- **视频处理**: FFmpeg
- **ASR**: 阿里云智能语音交互 (录音文件识别)
- **AI**: AntChat API (DeepSeek-V3)
- **存储**: 阿里云 OSS (音频中转)

## 环境要求

- Node.js >= 18
- Python >= 3.10
- FFmpeg (需安装并加入 PATH)

## 快速开始

### 1. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量（可选，已内置默认值）

```bash
# 阿里云 ASR
export ALIYUN_ASR_AK_ID="your-asr-ak-id"
export ALIYUN_ASR_AK_SECRET="your-asr-ak-secret"
export ALIYUN_ASR_APPKEY="your-asr-appkey"

# 阿里云 OSS
export ALIYUN_OSS_AK_ID="your-oss-ak-id"
export ALIYUN_OSS_AK_SECRET="your-oss-ak-secret"
export ALIYUN_OSS_BUCKET="xclip-xco"
export ALIYUN_OSS_ENDPOINT="oss-cn-beijing.aliyuncs.com"

# AntChat AI
export ANTCHAT_API_KEY="your-antchat-api-key"
```

### 3. 启动后端

```bash
cd backend
python main.py
```

后端将在 `http://localhost:8000` 启动。

### 4. 安装前端依赖

```bash
cd frontend
npm install
```

### 5. 启动前端

```bash
cd frontend
npm run dev
```

前端将在 `http://localhost:3000` 启动，自动代理 API 请求到后端。

## 项目结构

```
xclip_v1/
├── backend/
│   ├── main.py              # FastAPI 主入口
│   ├── config.py             # 配置管理
│   ├── models.py             # 数据模型
│   ├── task_manager.py       # 任务状态管理
│   ├── requirements.txt      # Python 依赖
│   └── services/
│       ├── asr_service.py    # ASR 语音转写
│       ├── ai_service.py     # AI 切割 + 标题生成
│       ├── cover_service.py  # 封面生成
│       └── ffmpeg_service.py # FFmpeg 视频处理
├── frontend/
│   ├── src/
│   │   ├── App.tsx           # 主应用组件
│   │   ├── main.tsx          # 入口文件
│   │   ├── services/
│   │   │   └── api.ts        # API 调用层
│   │   └── components/
│   │       ├── UploadStep.tsx # 上传步骤
│   │       ├── ASRStep.tsx    # ASR 转写步骤
│   │       ├── SplitStep.tsx  # 智能切割步骤
│   │       ├── TitleStep.tsx  # 标题生成步骤
│   │       ├── CoverStep.tsx  # 封面生成步骤
│   │       ├── BGMStep.tsx    # BGM 上传步骤
│   │       └── ExportStep.tsx # 批量导出步骤
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
└── README.md
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/upload | 上传视频文件 |
| POST | /api/asr | ASR 语音转写 |
| POST | /api/split | AI 智能切割 |
| POST | /api/title | 生成标题 |
| POST | /api/cover | 生成封面 |
| POST | /api/bgm/upload | 上传 BGM |
| POST | /api/export | 批量导出 |
| GET  | /api/status/{task_id} | 查询任务状态 |
| GET  | /api/download/{task_id}/{filename} | 下载文件 |



# 使用
cd /Users/xuchuou/Documents/xclip/xclip_v1/backend && python3 main.py
cd /Users/xuchuou/Documents/xclip/xclip_v1/frontend && npm run dev