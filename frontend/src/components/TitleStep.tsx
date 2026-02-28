import { useState } from 'react';
import { Button, Typography, Space, Spin, List, Tag, Input, Collapse } from 'antd';
import { FileTextOutlined, ThunderboltOutlined, EditOutlined } from '@ant-design/icons';
import { generateTitles, formatTime } from '../services/api';
import type { Clip } from '../services/api';

const { Title, Text, Paragraph } = Typography;

interface TitleStepProps {
  taskId: string;
  clips: Clip[];
  onComplete: (updatedClips: Array<{ clip_index: number; title: string; duration: number }>) => void;
}

function TitleStep({ taskId, clips, onComplete }: TitleStepProps) {
  const [loading, setLoading] = useState(false);
  const [titledClips, setTitledClips] = useState<
    Array<{ clip_index: number; title: string; duration: number }>
  >([]);
  const [error, setError] = useState<string>('');

  const handleGenerateTitles = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await generateTitles(taskId);
      setTitledClips(result.clips);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : '标题生成失败，请重试';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleTitleChange = (clipIndex: number, newTitle: string) => {
    setTitledClips((prev) =>
      prev.map((item) =>
        item.clip_index === clipIndex ? { ...item, title: newTitle } : item,
      ),
    );
  };

  const handleConfirm = () => {
    onComplete(titledClips);
  };

  const getClipTranscriptText = (clip: Clip): string => {
    if (clip.sentences && clip.sentences.length > 0) {
      return clip.sentences.map((sentence) => sentence.text).join('');
    }
    return '（无转写文字）';
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <FileTextOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          AI 标题生成
        </Title>
        <Text type="secondary">
          为 {clips.length} 个视频片段自动生成吸引人的短视频标题
        </Text>
      </div>

      {titledClips.length === 0 && !loading && (
        <>
          <Collapse
            ghost
            items={clips.map((clip) => ({
              key: clip.clip_index,
              label: (
                <Space>
                  <Tag color="blue">片段 {clip.clip_index + 1}</Tag>
                  <Tag color="green">{Math.round(clip.duration)}s</Tag>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {formatTime(clip.start_time)} - {formatTime(clip.end_time)}
                  </Text>
                </Space>
              ),
              children: (
                <Paragraph
                  style={{
                    color: '#94a3b8',
                    fontSize: 13,
                    lineHeight: 1.8,
                    margin: 0,
                    padding: '4px 12px',
                    background: 'rgba(99, 102, 241, 0.05)',
                    borderRadius: 6,
                  }}
                >
                  {getClipTranscriptText(clip)}
                </Paragraph>
              ),
            }))}
            style={{
              background: 'rgba(0,0,0,0.2)',
              borderRadius: 8,
            }}
          />
          <div style={{ textAlign: 'center', padding: '20px 0' }}>
            <Button
              type="primary"
              size="large"
              icon={<ThunderboltOutlined />}
              onClick={handleGenerateTitles}
              style={{
                height: 48,
                paddingInline: 32,
                background: 'linear-gradient(135deg, #6366f1, #a855f7)',
                border: 'none',
              }}
            >
              生成标题
            </Button>
            {error && (
              <Text type="danger" style={{ display: 'block', marginTop: 16 }}>
                {error}
              </Text>
            )}
          </div>
        </>
      )}

      {loading && (
        <div style={{ textAlign: 'center', padding: '60px 0' }}>
          <Spin size="large" />
          <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
            AI 正在为每个片段生成标题...
          </Text>
        </div>
      )}

      {titledClips.length > 0 && (
        <>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <Tag color="purple">已生成 {titledClips.length} 个标题（可编辑）</Tag>
            <Button type="primary" onClick={handleConfirm}>
              确认并继续
            </Button>
          </div>
          <List
            dataSource={titledClips}
            style={{
              background: 'rgba(0,0,0,0.2)',
              borderRadius: 8,
              padding: 8,
            }}
            renderItem={(item) => {
              const originalClip = clips.find((c) => c.clip_index === item.clip_index);
              return (
                <List.Item
                  style={{
                    padding: '12px 16px',
                    borderBottom: '1px solid rgba(255,255,255,0.05)',
                  }}
                >
                  <Space direction="vertical" style={{ width: '100%' }} size="middle">
                    <Space>
                      <Tag color="blue">片段 {item.clip_index + 1}</Tag>
                      <Tag color="green">{Math.round(item.duration)}s</Tag>
                      {originalClip && (
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {formatTime(originalClip.start_time)} -{' '}
                          {formatTime(originalClip.end_time)}
                        </Text>
                      )}
                    </Space>
                    {originalClip && (
                      <div
                        style={{
                          background: 'rgba(99, 102, 241, 0.05)',
                          borderRadius: 6,
                          padding: '8px 12px',
                          borderLeft: '3px solid rgba(99, 102, 241, 0.3)',
                        }}
                      >
                        <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 4 }}>
                          📄 片段文字内容：
                        </Text>
                        <Text style={{ color: '#94a3b8', fontSize: 13, lineHeight: 1.6 }}>
                          {getClipTranscriptText(originalClip)}
                        </Text>
                      </div>
                    )}
                    <Input
                      prefix={<EditOutlined style={{ color: '#6366f1' }} />}
                      value={item.title}
                      onChange={(event) => handleTitleChange(item.clip_index, event.target.value)}
                      maxLength={10}
                      showCount
                      style={{
                        background: 'rgba(99, 102, 241, 0.08)',
                        borderColor: 'rgba(99, 102, 241, 0.3)',
                      }}
                      placeholder="输入标题（最多10字）"
                    />
                  </Space>
                </List.Item>
              );
            }}
          />
        </>
      )}
    </Space>
  );
}

export default TitleStep;
