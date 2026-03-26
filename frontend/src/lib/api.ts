const API_BASE = 'http://localhost:8001/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

// Exercises
export function getExercises(location?: string) {
  const q = location ? `?location=${location}` : '';
  return request<Exercise[]>(`/exercises${q}`);
}

export function getExercise(id: number) {
  return request<Exercise>(`/exercises/${id}`);
}

// Sessions
export function startSession(location: string) {
  return request<WorkoutSession>('/sessions', {
    method: 'POST',
    body: JSON.stringify({ location }),
  });
}

export function finishSession(id: number) {
  return request<WorkoutSession>(`/sessions/${id}/finish`, { method: 'PUT' });
}

export function getSessions() {
  return request<WorkoutSession[]>('/sessions');
}

export function getSession(id: number) {
  return request<WorkoutSession>('/sessions/' + id);
}

export function getLatestSession() {
  return request<WorkoutSession>('/sessions/latest');
}

export function logExercise(sessionId: number, data: LogExerciseData) {
  return request<SessionExercise>(`/sessions/${sessionId}/exercises`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

// AI Chat
export function chatWithAI(data: AIChatRequest) {
  return request<AIChatResponse>('/ai/chat', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

// Stats
export function getStats() {
  return request<Stats>('/stats');
}

export function getMuscleBalance() {
  return request<MuscleBalance>('/stats/muscle-balance');
}

// Types
export interface Exercise {
  id: number;
  name: string;
  muscle_group: string;
  equipment: string;
  location: string;
  description: string;
  image_url: string;
}

export interface WorkoutSession {
  id: number;
  date: string;
  location: string;
  start_time: string;
  end_time: string | null;
  total_duration_minutes: number | null;
  notes: string | null;
  exercises?: SessionExercise[];
}

export interface SessionExercise {
  id: number;
  session_id: number;
  exercise_id: number;
  exercise_name?: string;
  muscle_group?: string;
  sets_completed: number;
  reps: number;
  weight_lbs: number;
  rest_time_seconds: number;
  form_rating: number;
  notes: string;
  completed_at: string;
}

export interface LogExerciseData {
  exercise_id: number;
  sets_completed: number;
  reps: number;
  weight_lbs: number;
  rest_time_seconds: number;
  form_rating: number;
  notes: string;
}

export interface AIChatRequest {
  message: string;
  session_id?: number;
  provider: 'anthropic' | 'openai';
  api_key: string;
}

export interface AIChatResponse {
  response: string;
  provider: string;
}

export interface Stats {
  total_sessions: number;
  avg_duration_minutes: number;
  avg_rest_time_seconds: number;
  last_workout_date: string | null;
  muscle_group_frequency: Record<string, number>;
  sessions_this_week: number;
}

export interface MuscleBalance {
  [group: string]: {
    status: string;
    last_trained: string | null;
    times_trained: number;
  };
}
