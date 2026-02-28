import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 600000,
});

export interface Sentence {
  index: number;
  text: string;
  start_time: number;
  end_time: number;
}

export interface Clip {
  clip_index: number;
  sentences: Sentence[];
  start_time: number;
  end_time: number;
  duration: number;
  title: string | null;
  cover_path: string | null;
  output_path: string | null;
}

export interface TaskStatus {
  task_id: string;
  status: string;
  video_filename: string | null;
  progress: number;
  current_step: string | null;
  error: string | null;
  has_asr: boolean;
  has_clips: boolean;
  has_bgm: boolean;
  clip_count: number;
  clips?: Clip[];
  sentences?: Sentence[];
}

export async function uploadVideo(file: File): Promise<{ task_id: string; filename: string }> {
  const formData = new FormData();
  formData.append('file', file);
  const response = await apiClient.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

export async function runASR(taskId: string): Promise<{ sentence_count: number; sentences: Sentence[] }> {
  const response = await apiClient.post('/asr', { task_id: taskId });
  return response.data;
}

export async function splitVideo(taskId: string): Promise<{ clip_count: number; clips: Clip[] }> {
  const response = await apiClient.post('/split', { task_id: taskId });
  return response.data;
}

export async function generateTitles(taskId: string): Promise<{ clips: Array<{ clip_index: number; title: string; duration: number }> }> {
  const response = await apiClient.post('/title', { task_id: taskId });
  return response.data;
}

export async function generateCovers(taskId: string): Promise<{ covers: Array<{ clip_index: number; cover_url: string }> }> {
  const response = await apiClient.post('/cover', { task_id: taskId });
  return response.data;
}

export async function uploadBGM(taskId: string, file: File): Promise<{ bgm_filename: string }> {
  const formData = new FormData();
  formData.append('file', file);
  const response = await apiClient.post(`/bgm/upload?task_id=${taskId}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

export async function exportClips(
  taskId: string,
  selectedClips?: number[],
): Promise<{ download_url: string; clip_count: number }> {
  const response = await apiClient.post('/export', {
    task_id: taskId,
    selected_clips: selectedClips,
  });
  return response.data;
}

export async function getTaskStatus(taskId: string): Promise<TaskStatus> {
  const response = await apiClient.get(`/status/${taskId}`);
  return response.data;
}

export function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.floor(seconds % 60);
  return `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
}
