import { useState } from 'react';
import {
  Button,
  Typography,
  Space,
  Spin,
  Table,
  Checkbox,
  Tag,
  Result,
} from 'antd';
import {
  ExportOutlined,
  DownloadOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import { exportClips, formatTime } from '../services/api';
import type { Clip } from '../services/api';

const { Title, Text } = Typography;

interface ExportStepProps {
  taskId: string;
  clips: Clip[];
  bgmFilename: string;
}

function ExportStep({ taskId, clips, bgmFilename }: ExportStepProps) {
  const [loading, setLoading] = useState(false);
  const [selectedClipIndices, setSelectedClipIndices] = useState<number[]>(
    clips.map((c) => c.clip_index),
  );
  const [downloadUrl, setDownloadUrl] = useState<string>('');
  const [exportedCount, setExportedCount] = useState(0);
  const [error, setError] = useState<string>('');

  const handleExport = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await exportClips(
        taskId,
        selectedClipIndices.length === clips.length ? undefined : selectedClipIndices,
      );
      setDownloadUrl(result.download_url);
      setExportedCount(result.clip_count);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : '导出失败，请重试';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectAll = (checked: boolean) => {
    setSelectedClipIndices(checked ? clips.map((c) => c.clip_index) : []);
  };

  const handleToggleClip = (clipIndex: number, checked: boolean) => {
    setSelectedClipIndices((prev) =>
      checked ? [...prev, clipIndex] : prev.filter((i) => i !== clipIndex),
    );
  };

  const columns = [
    {
      title: (
        <Checkbox
          checked={selectedClipIndices.length === clips.length}
          indeterminate={
            selectedClipIndices.length > 0 && selectedClipIndices.length < clips.length
          }
          onChange={(e) => handleSelectAll(e.target.checked)}
        />
      ),
      dataIndex: 'clip_index',
      key: 'select',
      width: 50,
      render: (clipIndex: number) => (
        <Checkbox
          checked={selectedClipIndices.includes(clipIndex)}
          onChange={(e) => handleToggleClip(clipIndex, e.target.checked)}
        />
      ),
    },
    {
      title: '封面',
      key: 'cover',
      width: 80,
      render: () => (
        <Tag color="gold" style={{ fontSize: 11 }}>
          🖼 自动生成
        </Tag>
      ),
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      render: (title: string | null, record: Clip) => (
        <Text style={{ color: '#e2e8f0' }}>
          {title || `片段 ${record.clip_index + 1}`}
        </Text>
      ),
    },
    {
      title: '时间范围',
      key: 'time',
      width: 150,
      render: (_: unknown, record: Clip) => (
        <Text type="secondary" style={{ fontSize: 12 }}>
          {formatTime(record.start_time)} - {formatTime(record.end_time)}
        </Text>
      ),
    },
    {
      title: '时长',
      dataIndex: 'duration',
      key: 'duration',
      width: 80,
      render: (duration: number) => <Tag color="blue">{Math.round(duration)}s</Tag>,
    },
  ];

  if (downloadUrl) {
    return (
      <Result
        icon={<CheckCircleOutlined style={{ color: '#6366f1' }} />}
        title={<span style={{ color: '#e2e8f0' }}>导出完成！</span>}
        subTitle={
          <span style={{ color: '#94a3b8' }}>
            成功导出 {exportedCount} 个视频片段（含封面图 + 标题 JSON）
            {bgmFilename && `，已混入 BGM: ${bgmFilename}`}
          </span>
        }
        extra={[
          <Button
            key="download"
            type="primary"
            size="large"
            icon={<DownloadOutlined />}
            href={downloadUrl}
            style={{
              background: 'linear-gradient(135deg, #6366f1, #a855f7)',
              border: 'none',
            }}
          >
            下载 ZIP 压缩包
          </Button>,
        ]}
      />
    );
  }

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ textAlign: 'center' }}>
        <Title level={4} style={{ color: '#e2e8f0' }}>
          <ExportOutlined style={{ marginRight: 8, color: '#6366f1' }} />
          确认批量导出
        </Title>
        <Text type="secondary">
          选择要导出的片段，系统将自动切割视频、生成封面图
          {bgmFilename && '、混入 BGM'}
          并打包下载
        </Text>
      </div>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Space>
          <Tag color="purple">
            已选择 {selectedClipIndices.length} / {clips.length} 个片段
          </Tag>
          {bgmFilename && <Tag color="green">🎵 BGM: {bgmFilename}</Tag>}
        </Space>
        <Button
          type="primary"
          size="large"
          icon={<ExportOutlined />}
          onClick={handleExport}
          loading={loading}
          disabled={selectedClipIndices.length === 0}
          style={{
            background: 'linear-gradient(135deg, #6366f1, #a855f7)',
            border: 'none',
          }}
        >
          开始导出
        </Button>
      </div>

      {error && (
        <Text type="danger" style={{ textAlign: 'center', display: 'block' }}>
          {error}
        </Text>
      )}

      {loading && (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Spin size="large" />
          <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
            正在切割视频并打包导出，请耐心等待...
          </Text>
        </div>
      )}

      {!loading && (
        <Table
          dataSource={clips}
          columns={columns}
          rowKey="clip_index"
          pagination={false}
          size="small"
          style={{
            background: 'rgba(0,0,0,0.2)',
            borderRadius: 8,
          }}
        />
      )}
    </Space>
  );
}

export default ExportStep;
