import { writable, derived } from 'svelte/store';

// Settings (persisted in localStorage)
function createPersisted<T>(key: string, initial: T) {
  const stored = typeof window !== 'undefined' ? localStorage.getItem(key) : null;
  const value = stored ? JSON.parse(stored) : initial;
  const store = writable<T>(value);
  store.subscribe((v) => {
    if (typeof window !== 'undefined') {
      localStorage.setItem(key, JSON.stringify(v));
    }
  });
  return store;
}

export const settings = createPersisted('gymtracker_settings', {
  provider: 'anthropic' as 'anthropic' | 'openai',
  apiKey: '',
  userName: '',
});

// Workout Timer
export const workoutStartTime = writable<number | null>(null);
export const workoutElapsed = writable(0);
export const isWorkoutActive = writable(false);

// Rest Timer
export const restStartTime = writable<number | null>(null);
export const restElapsed = writable(0);
export const isResting = writable(false);

// Current Session
export const currentSessionId = writable<number | null>(null);
export const currentLocation = writable<'casa' | 'academia' | null>(null);

// Chat messages (UI state)
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}
export const chatMessages = writable<ChatMessage[]>([]);

// Format time helper
export function formatTime(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) {
    return `${h}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  }
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

// Muscle group display info
export const muscleGroups: Record<string, { label: string; icon: string }> = {
  peito:   { label: 'Peito',   icon: '🫁' },
  costas:  { label: 'Costas',  icon: '🔙' },
  ombros:  { label: 'Ombros',  icon: '💪' },
  biceps:  { label: 'Bíceps',  icon: '💪' },
  triceps: { label: 'Tríceps', icon: '🦾' },
  pernas:  { label: 'Pernas',  icon: '🦵' },
  core:    { label: 'Core',    icon: '🎯' },
};
