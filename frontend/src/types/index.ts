export interface LeaderboardEntry {
  rank: number;
  submission_id: string;
  contestant: string;
  score: number;
  p50_ms: number;
  p90_ms: number;
  p99_ms: number;
  tps: number;
  error_rate: number;
  valid_rate: number;
  delta_rank?: number;
  status?: string; // e.g. "LIVE"
}

export interface LeaderboardUpdate {
  type: "leaderboard_update";
  entries: LeaderboardEntry[];
}

export interface MetricPulse {
  type: "metric_pulse";
  run_id: string;
  submission_id: string;
  contestant: string;
  p50_ms: number;
  p99_ms: number;
  current_tps: number;
  total_requests: number;
  error_rate: number;
  elapsed_sec: number;
}

export interface ContainerEvent {
  type: "container_event";
  submission_id: string;
  event: string;
  timestamp: string;
  contestant?: string;
}

export interface RunCompleted {
  type: "run_completed";
  run_id: string;
  submission_id: string;
  final_score: number;
  rank: number;
}

export type WSMessage = LeaderboardUpdate | MetricPulse | ContainerEvent | RunCompleted;

export interface SubmissionResponse {
  id: string;
  contestant: string;
  language: string;
  status: string;
}

export interface BenchmarkConfig {
  concurrency: number;
  rps: number;
  duration_sec: number;
}

export interface BenchmarkResponse {
  run_id: string;
  submission_id: string;
  status: string;
}

export interface LeaderboardResponse {
  entries: LeaderboardEntry[];
}
