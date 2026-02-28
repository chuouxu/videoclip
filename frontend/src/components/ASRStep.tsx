import { useState } from 'react';
import { Button, Typography, Space, Spin, List, Tag } from 'antd';
import { AudioOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { runASR, formatTime } from '../services/api';
import type { Sentence } from '../services/api';

const { Title, Text } = Typography;

interface ASRStepProps {
  taskId: string;
  onComplete: (sentences: Sentence[]) => void;
}

function ASRStep({ taskId, onComplete }: ASRStepProps) {
  const [loading, setLoading] = useState(false);
  const [sentences, setSentences] = useState<Sentence[]>([]);
  const [error, setError] = useState<string>('');

  const handleRunASR = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await runASR(taskId);
      setSentences(result.sentences);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'ASR 转写失败，请重试';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = () => {
    onComplete(sentences);
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <AudioOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          ASR 语音转写
        </Title>
        <Text type="secondary">
          使用 AI 将视频中的语音转写为句级文本，支持中英文识别
        </Text>
      </div>

      {sentences.length === 0 && !loading && (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Button
            type="primary"
            size="large"
            icon={<ThunderboltOutlined />}
            onClick={handleRunASR}
            style={{
              height: 48,
              paddingInline: 32,
              background: 'linear-gradient(135deg, #6366f1, #a855f7)',
              border: 'none',
            }}
          >
            开始 ASR 转写
          </Button>
          {error && (
            <Text type="danger" style={{ display: 'block', marginTop: 16 }}>
              {error}
            </Text>
          )}
        </div>
      )}

      {loading && (
        <div style={{ textAlign: 'center', padding: '60px 0' }}>
          <Spin size="large" />
          <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
            正在进行语音转写，长视频可能需要几分钟，请耐心等待...
          </Text>
        </div>
      )}

      {sentences.length > 0 && (
        <>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <Tag color="purple">共识别 {sentences.length} 个句子</Tag>
            <Button type="primary" onClick={handleConfirm}>
              确认并继续
            </Button>
          </div>
          <List
            dataSource={sentences}
            style={{
              maxHeight: 400,
              overflow: 'auto',
              background: 'rgba(0,0,0,0.2)',
              borderRadius: 8,
              padding: 8,
            }}
            renderItem={(sentence) => (
              <List.Item
                style={{
                  padding: '8px 16px',
                  borderBottom: '1px solid rgba(255,255,255,0.05)',
                }}
              >
                <Space>
                  <Tag color="blue" style={{ minWidth: 100, textAlign: 'center' }}>
                    {formatTime(sentence.start_time)} - {formatTime(sentence.end_time)}
                  </Tag>
                  <Text style={{ color: '#e2e8f0' }}>{sentence.text}</Text>
                </Space>
              </List.Item>
            )}
          />
        </>
      )}
    </Space>
  );
}

export default ASRStep;
