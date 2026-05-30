import axios from 'axios';
import { SubmissionResponse, BenchmarkConfig, BenchmarkResponse, LeaderboardResponse } from '../types';

const API_BASE_URL = 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

apiClient.interceptors.request.use((config) => {
  const apiKey = localStorage.getItem('crucible_api_key');
  if (apiKey) {
    config.headers.Authorization = `Bearer ${apiKey}`;
  }
  return config;
});

export const uploadSubmission = async (
  file: File,
  language: string,
  onUploadProgress?: (progressEvent: any) => void
): Promise<SubmissionResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('language', language);

  const response = await apiClient.post<SubmissionResponse>('/submissions/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress
  });
  return response.data;
};

export const getSubmission = async (id: string): Promise<SubmissionResponse> => {
  const response = await apiClient.get<SubmissionResponse>(`/submissions/${id}`);
  return response.data;
};

export const startBenchmark = async (submissionId: string, config: BenchmarkConfig): Promise<BenchmarkResponse> => {
  const response = await apiClient.post<BenchmarkResponse>(`/submissions/${submissionId}/benchmark`, config);
  return response.data;
};

export const getLeaderboard = async (): Promise<LeaderboardResponse> => {
  const response = await apiClient.get<any>('/leaderboard');
  if (Array.isArray(response.data)) {
    return { entries: response.data };
  }
  return response.data;
};
