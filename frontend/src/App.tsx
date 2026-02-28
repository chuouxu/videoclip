import { useState, useCallback } from 'react';
import { ConfigProvider, Layout, Steps, Typography, theme, message } from 'antd';
import {
  UploadOutlined,
  AudioOutlined,
  ScissorOutlined,
  FileTextOutlined,
  SoundOutlined,
  ExportOutlined,
} from '@ant-design/icons';
import zhCN from 'antd/locale/zh_CN';
import UploadStep from './components/UploadStep';
import ASRStep from './components/ASRStep';
import SplitStep from './components/SplitStep';
import TitleStep from './components/TitleStep';
import BGMStep from './components/BGMStep';
import ExportStep from './components/ExportStep';
import type { Clip, Sentence } from './services/api';

const { Header, Content } = Layout;
const { Title } = Typography;

const STEP_ITEMS = [
  { title: '上传视频', icon: <UploadOutlined /> },
  { title: 'ASR 转写', icon: <AudioOutlined /> },
  { title: '智能切割', icon: <ScissorOutlined /> },
  { title: '生成标题', icon: <FileTextOutlined /> },
  { title: '添加 BGM', icon: <SoundOutlined /> },
  { title: '批量导出', icon: <ExportOutlined /> },
];

function App() {
  const [currentStep, setCurrentStep] = useState(0);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [videoFilename, setVideoFilename] = useState<string>('');
  const [sentences, setSentences] = useState<Sentence[]>([]);
  const [clips, setClips] = useState<Clip[]>([]);
  const [bgmFilename, setBgmFilename] = useState<string>('');
  const [messageApi, contextHolder] = message.useMessage();

  const goToNextStep = useCallback(() => {
    setCurrentStep((prev) => Math.min(prev + 1, STEP_ITEMS.length - 1));
  }, []);

  const handleUploadComplete = useCallback(
    (newTaskId: string, filename: string) => {
      setTaskId(newTaskId);
      setVideoFilename(filename);
      messageApi.success('视频上传成功！');
      goToNextStep();
    },
    [messageApi, goToNextStep],
  );

  const handleASRComplete = useCallback(
    (newSentences: Sentence[]) => {
      setSentences(newSentences);
      messageApi.success(`ASR 转写完成，共识别 ${newSentences.length} 个句子`);
      goToNextStep();
    },
    [messageApi, goToNextStep],
  );

  const handleSplitComplete = useCallback(
    (newClips: Clip[]) => {
      setClips(newClips);
      messageApi.success(`智能切割完成，共生成 ${newClips.length} 个片段`);
      goToNextStep();
    },
    [messageApi, goToNextStep],
  );

  const handleTitleComplete = useCallback(
    (updatedClips: Array<{ clip_index: number; title: string; duration: number }>) => {
      setClips((prev) =>
        prev.map((clip) => {
          const updated = updatedClips.find((u) => u.clip_index === clip.clip_index);
          return updated ? { ...clip, title: updated.title } : clip;
        }),
      );
      messageApi.success('标题生成完成！');
      goToNextStep();
    },
    [messageApi, goToNextStep],
  );

  const handleBGMComplete = useCallback(
    (filename: string) => {
      setBgmFilename(filename);
      messageApi.success('BGM 上传成功！');
      goToNextStep();
    },
    [messageApi, goToNextStep],
  );

  const handleBGMSkip = useCallback(() => {
    messageApi.info('已跳过 BGM 添加');
    goToNextStep();
  }, [messageApi, goToNextStep]);

  const renderCurrentStep = () => {
    switch (currentStep) {
      case 0:
        return <UploadStep onComplete={handleUploadComplete} />;
      case 1:
        return <ASRStep taskId={taskId!} onComplete={handleASRComplete} />;
      case 2:
        return (
          <SplitStep
            taskId={taskId!}
            sentences={sentences}
            onComplete={handleSplitComplete}
          />
        );
      case 3:
        return <TitleStep taskId={taskId!} clips={clips} onComplete={handleTitleComplete} />;
      case 4:
        return (
          <BGMStep taskId={taskId!} onComplete={handleBGMComplete} onSkip={handleBGMSkip} />
        );
      case 5:
        return (
          <ExportStep
            taskId={taskId!}
            clips={clips}
            bgmFilename={bgmFilename}
          />
        );
      default:
        return null;
    }
  };

  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorPrimary: '#6366f1',
          borderRadius: 8,
          fontSize: 14,
        },
      }}
    >
      {contextHolder}
      <Layout style={{ minHeight: '100vh', background: '#0f0f23' }}>
        <Header
          style={{
            background: 'linear-gradient(135deg, #1a1a3e 0%, #0f0f23 100%)',
            display: 'flex',
            alignItems: 'center',
            padding: '0 32px',
            borderBottom: '1px solid rgba(99, 102, 241, 0.2)',
          }}
        >
          <Title
            level={3}
            style={{
              margin: 0,
              color: '#fff',
              background: 'linear-gradient(135deg, #6366f1, #a855f7)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}
          >
            ✂️ XClip - 智能视频切片工具
          </Title>
        </Header>
        <Content style={{ padding: '24px 48px', maxWidth: 1200, margin: '0 auto', width: '100%' }}>
          <Steps
            current={currentStep}
            items={STEP_ITEMS}
            style={{ marginBottom: 32 }}
            size="small"
            onChange={(step) => {
              if (step < currentStep) {
                setCurrentStep(step);
              }
            }}
          />
          <div
            style={{
              background: 'rgba(255,255,255,0.03)',
              borderRadius: 12,
              padding: 32,
              border: '1px solid rgba(99, 102, 241, 0.15)',
              minHeight: 400,
            }}
          >
            {renderCurrentStep()}
          </div>
        </Content>
      </Layout>
    </ConfigProvider>
  );
}

export default App;
