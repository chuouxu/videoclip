import { useState } from 'react';
import { Button, Typography, Space, Spin, Card, Tag, Row, Col } from 'antd';
import { ScissorOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { splitVideo, formatTime } from '../services/api';
import type { Clip, Sentence } from '../services/api';

const { Title, Text } = Typography;

interface SplitStepProps {
  taskId: string;
  sentences: Sentence[];
  onComplete: (clips: Clip[]) => void;
}

function SplitStep({ taskId, sentences, onComplete }: SplitStepProps) {
  const [loading, setLoading] = useState(false);
  const [clips, setClips] = useState<Clip[]>([]);
  const [error, setError] = useState<string>('');

  const handleSplit = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await splitVideo(taskId);
      setClips(result.clips);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : '智能切割失败，请重试';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = () => {
    onComplete(clips);
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <ScissorOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          AI 智能切割
        </Title>
        <Text type="secondary">
          AI 将根据语义自动将 {sentences.length} 个句子切割为约 1 分钟的视频片段
        </Text>
      </div>

      {clips.length === 0 && !loading && (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Button
            type="primary"
            size="large"
            icon={<ThunderboltOutlined />}
            onClick={handleSplit}
            style={{
              height: 48,
              paddingInline: 32,
              background: 'linear-gradient(135deg, #6366f1, #a855f7)',
              border: 'none',
            }}
          >
            开始智能切割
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
            AI 正在分析语义并进行智能切割...
          </Text>
        </div>
      )}

      {clips.length > 0 && (
        <>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <Tag color="purple">共切割为 {clips.length} 个片段</Tag>
            <Button type="primary" onClick={handleConfirm}>
              确认并继续
            </Button>
          </div>
          <Row gutter={[16, 16]}>
            {clips.map((clip) => (
              <Col xs={24} sm={12} lg={8} key={clip.clip_index}>
                <Card
                  size="small"
                  style={{
                    background: 'rgba(99, 102, 241, 0.08)',
                    borderColor: 'rgba(99, 102, 241, 0.2)',
                  }}
                  title={
                    <Space>
                      <Tag color="blue">片段 {clip.clip_index + 1}</Tag>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        {Math.round(clip.duration)}s
                      </Text>
                    </Space>
                  }
                >
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {formatTime(clip.start_time)} - {formatTime(clip.end_time)}
                  </Text>
                  <div
                    style={{
                      marginTop: 8,
                      maxHeight: 80,
                      overflow: 'hidden',
                      color: '#94a3b8',
                      fontSize: 12,
                    }}
                  >
                    {clip.sentences.map((s) => s.text).join(' ')}
                  </div>
                </Card>
              </Col>
            ))}
          </Row>
        </>
      )}
    </Space>
  );
}

export default SplitStep;
