import { useState } from 'react';
import { Upload, Button, Typography, Space, Tag } from 'antd';
import { SoundOutlined, UploadOutlined, ForwardOutlined } from '@ant-design/icons';
import { uploadBGM } from '../services/api';

const { Dragger } = Upload;
const { Title, Text } = Typography;

interface BGMStepProps {
  taskId: string;
  onComplete: (filename: string) => void;
  onSkip: () => void;
}

function BGMStep({ taskId, onComplete, onSkip }: BGMStepProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadedFilename, setUploadedFilename] = useState<string>('');

  const handleUpload = async (file: File) => {
    setUploading(true);
    try {
      const result = await uploadBGM(taskId, file);
      setUploadedFilename(result.bgm_filename);
      onComplete(result.bgm_filename);
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : 'BGM 上传失败';
      console.error('BGM upload failed:', errorMessage);
    } finally {
      setUploading(false);
    }
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <SoundOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          添加背景音乐
        </Title>
        <Text type="secondary">
          上传 MP3 格式的背景音乐，将自动混入所有视频片段（可选步骤）
        </Text>
      </div>

      {!uploadedFilename && (
        <>
          <Dragger
            accept=".mp3,.wav,.aac,.flac,.ogg,.m4a"
            showUploadList={false}
            disabled={uploading}
            beforeUpload={(file) => {
              handleUpload(file);
              return false;
            }}
            style={{
              padding: '40px 20px',
              background: 'rgba(99, 102, 241, 0.05)',
              borderColor: 'rgba(99, 102, 241, 0.3)',
              borderRadius: 12,
            }}
          >
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ color: '#6366f1', fontSize: 48 }} />
            </p>
            <p style={{ color: '#e2e8f0', fontSize: 16 }}>点击或拖拽音频文件上传 BGM</p>
            <p style={{ color: '#94a3b8', fontSize: 13 }}>
              支持 MP3、WAV、AAC、FLAC 等格式，BGM 将以 15% 音量混入视频
            </p>
          </Dragger>

          <div style={{ textAlign: 'center' }}>
            <Button
              type="text"
              icon={<ForwardOutlined />}
              onClick={onSkip}
              style={{ color: '#94a3b8' }}
            >
              跳过此步骤，不添加 BGM
            </Button>
          </div>
        </>
      )}

      {uploadedFilename && (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Tag color="green" style={{ fontSize: 14, padding: '4px 12px' }}>
            ✅ BGM 已上传: {uploadedFilename}
          </Tag>
        </div>
      )}
    </Space>
  );
}

export default BGMStep;
