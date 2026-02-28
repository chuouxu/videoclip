import { useState } from 'react';
import { Button, Typography, Space, Spin, Row, Col, Card, Image, Tag } from 'antd';
import { PictureOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { generateCovers } from '../services/api';
import type { Clip } from '../services/api';

const { Title, Text } = Typography;

interface CoverStepProps {
  taskId: string;
  clips: Clip[];
  onComplete: (covers: Array<{ clip_index: number; cover_url: string }>) => void;
}

function CoverStep({ taskId, clips, onComplete }: CoverStepProps) {
  const [loading, setLoading] = useState(false);
  const [covers, setCovers] = useState<Array<{ clip_index: number; cover_url: string }>>([]);
  const [error, setError] = useState<string>('');

  const handleGenerateCovers = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await generateCovers(taskId);
      setCovers(result.covers);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : '封面生成失败，请重试';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = () => {
    onComplete(covers);
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <PictureOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          自动封面生成
        </Title>
        <Text type="secondary">
          从视频中截取关键帧并叠加标题文字，为 {clips.length} 个片段生成封面
        </Text>
      </div>

      {covers.length === 0 && !loading && (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Button
            type="primary"
            size="large"
            icon={<ThunderboltOutlined />}
            onClick={handleGenerateCovers}
            style={{
              height: 48,
              paddingInline: 32,
              background: 'linear-gradient(135deg, #6366f1, #a855f7)',
              border: 'none',
            }}
          >
            生成封面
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
            正在从视频中提取关键帧并生成封面...
          </Text>
        </div>
      )}

      {covers.length > 0 && (
        <>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <Tag color="purple">已生成 {covers.length} 张封面</Tag>
            <Button type="primary" onClick={handleConfirm}>
              确认并继续
            </Button>
          </div>
          <Row gutter={[16, 16]}>
            {covers.map((cover) => {
              const clip = clips.find((c) => c.clip_index === cover.clip_index);
              return (
                <Col xs={24} sm={12} lg={8} key={cover.clip_index}>
                  <Card
                    size="small"
                    style={{
                      background: 'rgba(99, 102, 241, 0.08)',
                      borderColor: 'rgba(99, 102, 241, 0.2)',
                    }}
                    cover={
                      <Image
                        src={cover.cover_url}
                        alt={`片段 ${cover.clip_index + 1} 封面`}
                        style={{ borderRadius: '8px 8px 0 0' }}
                        preview={{ mask: '预览' }}
                      />
                    }
                  >
                    <Card.Meta
                      title={
                        <Text style={{ color: '#e2e8f0', fontSize: 13 }}>
                          {clip?.title || `片段 ${cover.clip_index + 1}`}
                        </Text>
                      }
                    />
                  </Card>
                </Col>
              );
            })}
          </Row>
        </>
      )}
    </Space>
  );
}

export default CoverStep;
