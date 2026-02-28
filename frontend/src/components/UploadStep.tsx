import { useState } from 'react';
import { Upload, Button, Typography, Space, Progress, message } from 'antd';
import { InboxOutlined, VideoCameraOutlined } from '@ant-design/icons';
import { uploadVideo } from '../services/api';

const { Dragger } = Upload;
const { Title, Text } = Typography;

interface UploadStepProps {
  onComplete: (taskId: string, filename: string) => void;
}

function UploadStep({ onComplete }: UploadStepProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [errorText, setErrorText] = useState('');

  const handleUpload = async (file: File) => {
    setUploading(true);
    setUploadProgress(0);
    setErrorText('');

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 5;
        });
      }, 300);

      const result = await uploadVideo(file);

      clearInterval(progressInterval);
      setUploadProgress(100);

      setTimeout(() => {
        onComplete(result.task_id, result.filename);
      }, 500);
    } catch (error: unknown) {
      let errorMessage = '上传失败，请检查后端服务是否已启动（python main.py）';
      if (error && typeof error === 'object' && 'message' in error) {
        errorMessage = (error as Error).message;
        if (errorMessage.includes('Network Error') || errorMessage.includes('ERR_CONNECTION_REFUSED')) {
          errorMessage = '无法连接到后端服务，请确认已运行: cd backend && python main.py';
        }
      }
      console.error('Upload failed:', errorMessage);
      message.error(errorMessage);
      setErrorText(errorMessage);
      setUploading(false);
      setUploadProgress(0);
    }
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <VideoCameraOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          上传视频文件
        </Title>
        <Text type="secondary">
          支持 MP4、AVI、MOV、MKV、WAV 等格式，建议文件大小不超过 2GB
        </Text>
      </div>

      <Dragger
        accept=".mp4,.avi,.mov,.mkv,.wav,.mp3,.flv,.wmv,.webm"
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
          <InboxOutlined style={{ color: '#6366f1', fontSize: 48 }} />
        </p>
        <p style={{ color: '#e2e8f0', fontSize: 16 }}>点击或拖拽视频文件到此区域上传</p>
        <p style={{ color: '#94a3b8', fontSize: 13 }}>
          支持 1 小时以上的长视频，系统将自动进行分段处理
        </p>
      </Dragger>

      {errorText && !uploading && (
        <div
          style={{
            textAlign: 'center',
            padding: '12px 16px',
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: 8,
          }}
        >
          <Text type="danger">❌ {errorText}</Text>
        </div>
      )}

      {uploading && (
        <div style={{ textAlign: 'center' }}>
          <Progress
            percent={uploadProgress}
            strokeColor={{
              '0%': '#6366f1',
              '100%': '#a855f7',
            }}
            style={{ maxWidth: 400, margin: '0 auto' }}
          />
          <Text type="secondary" style={{ display: 'block', marginTop: 8 }}>
            正在上传视频文件...
          </Text>
        </div>
      )}
    </Space>
  );
}

export default UploadStep;
