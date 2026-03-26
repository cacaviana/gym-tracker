<script lang="ts">
  import { onMount } from 'svelte';
  import { getSessions, getSession, type WorkoutSession } from '$lib/api';

  let sessions = $state<WorkoutSession[]>([]);
  let loading = $state(true);
  let expandedId = $state<number | null>(null);

  const dateFormatter = new Intl.DateTimeFormat('pt-BR', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

  function toggle(id: number) {
    if (expandedId === id) {
      expandedId = null;
    } else {
      expandedId = id;
      // Load full session with exercises if not already loaded
      const session = sessions.find((s) => s.id === id);
      if (session && !session.exercises) {
        getSession(id).then((full) => {
          sessions = sessions.map((s) => (s.id === id ? full : s));
        });
      }
    }
  }

  function formatDate(dateStr: string): string {
    return dateFormatter.format(new Date(dateStr));
  }

  function formatDuration(minutes: number | null): string {
    if (minutes == null) return '--';
    if (minutes < 60) return `${Math.round(minutes)} min`;
    const h = Math.floor(minutes / 60);
    const m = Math.round(minutes % 60);
    return `${h}h ${m}min`;
  }

  function locationLabel(loc: string): string {
    return loc === 'casa' ? 'Casa' : loc === 'academia' ? 'Academia' : loc;
  }

  function stars(rating: number): string {
    const filled = Math.round(Math.max(0, Math.min(5, rating)));
    return '★'.repeat(filled) + '☆'.repeat(5 - filled);
  }

  function formatRestTime(seconds: number): string {
    if (seconds < 60) return `${seconds}s`;
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return s > 0 ? `${m}m ${s}s` : `${m}m`;
  }

  onMount(async () => {
    try {
      sessions = await getSessions();
    } catch (e) {
      console.error('Failed to load sessions:', e);
    } finally {
      loading = false;
    }
  });
</script>

<div class="page">
  <h1 class="page-title">Historico de Treinos</h1>
  <p class="page-subtitle">Acompanhe sua evolucao e reveja todos os seus treinos anteriores.</p>

  {#if loading}
    <div class="card" style="text-align: center; padding: 60px 28px;">
      <p class="loading-dots" style="font-size: 20px; color: var(--text-muted);">
        Carregando treinos
      </p>
    </div>
  {:else if sessions.length === 0}
    <div class="card" style="text-align: center; padding: 60px 28px;">
      <div style="font-size: 48px; margin-bottom: 16px;">📋</div>
      <h3 style="margin-bottom: 8px;">Nenhum treino registrado ainda</h3>
      <p>Comece seu primeiro treino!</p>
      <a href="/treino" class="btn btn--primary" style="margin-top: 24px;">
        Iniciar Treino
      </a>
    </div>
  {:else}
    {#each sessions as session (session.id)}
      <div class="session-card">
        <div
          class="session-card__header"
          onclick={() => toggle(session.id)}
          onkeydown={(e) => { if (e.key === 'Enter' || e.key === ' ') toggle(session.id); }}
          role="button"
          tabindex="0"
        >
          <div class="session-header-left">
            <span class="session-date">{formatDate(session.date)}</span>
            <div class="session-meta">
              <span class="badge {session.location === 'academia' ? 'badge--blue' : 'badge--teal'}">
                {session.location === 'casa' ? '🏠' : '🏋️'} {locationLabel(session.location)}
              </span>
              {#if session.total_duration_minutes}
                <span class="session-duration">
                  🕐 {formatDuration(session.total_duration_minutes)}
                </span>
              {/if}
              {#if session.exercises}
                <span class="session-exercise-count">
                  💪 {session.exercises.length} exercicio{session.exercises.length !== 1 ? 's' : ''}
                </span>
              {/if}
            </div>
          </div>
          <span class="session-toggle" class:rotated={expandedId === session.id}>
            ▼
          </span>
        </div>

        {#if expandedId === session.id}
          <div class="session-card__body">
            {#if session.exercises && session.exercises.length > 0}
              <div class="exercise-table-wrapper">
                <table class="exercise-table">
                  <thead>
                    <tr>
                      <th>Exercicio</th>
                      <th>Grupo Muscular</th>
                      <th>Series x Reps</th>
                      <th>Peso (lbs)</th>
                      <th>Forma</th>
                      <th>Descanso</th>
                    </tr>
                  </thead>
                  <tbody>
                    {#each session.exercises as ex (ex.id)}
                      <tr>
                        <td class="td-name">{ex.exercise_name || `Exercicio #${ex.exercise_id}`}</td>
                        <td>
                          {#if ex.muscle_group}
                            <span class="badge badge--teal">{ex.muscle_group}</span>
                          {:else}
                            --
                          {/if}
                        </td>
                        <td>{ex.sets_completed} x {ex.reps}</td>
                        <td>{ex.weight_lbs}</td>
                        <td class="td-stars">{stars(ex.form_rating)}</td>
                        <td>{formatRestTime(ex.rest_time_seconds)}</td>
                      </tr>
                    {/each}
                  </tbody>
                </table>
              </div>
              {#if session.notes}
                <div class="session-notes">
                  <strong>Notas:</strong> {session.notes}
                </div>
              {/if}
            {:else}
              <p style="color: var(--text-muted); padding: 16px 0;">
                Carregando detalhes do treino...
              </p>
            {/if}
          </div>
        {/if}
      </div>
    {/each}
  {/if}
</div>

<style>
  .session-header-left {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .session-date {
    font-size: 18px;
    font-weight: 500;
    color: var(--text-primary);
  }

  .session-meta {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .session-duration,
  .session-exercise-count {
    font-size: 14px;
    color: var(--text-muted);
    font-weight: 400;
  }

  .session-toggle {
    font-size: 14px;
    color: var(--text-muted);
    transition: transform 0.25s ease;
    flex-shrink: 0;
  }

  .session-toggle.rotated {
    transform: rotate(180deg);
  }

  .exercise-table-wrapper {
    overflow-x: auto;
    margin-top: 4px;
  }

  .exercise-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 15px;
  }

  .exercise-table th {
    text-align: left;
    font-size: 13px;
    font-weight: 500;
    color: var(--text-muted);
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border-teal);
  }

  .exercise-table td {
    padding: 12px;
    border-bottom: 1px solid var(--border-light);
    color: var(--text-primary);
  }

  .exercise-table tbody tr:last-child td {
    border-bottom: none;
  }

  .exercise-table tbody tr:hover {
    background: var(--bg-card-alt);
  }

  .td-name {
    font-weight: 500;
  }

  .td-stars {
    color: var(--accent-yellow);
    font-size: 16px;
    letter-spacing: 2px;
    white-space: nowrap;
  }

  .session-notes {
    margin-top: 16px;
    padding: 12px 16px;
    background: var(--bg-section);
    border-radius: var(--r-md);
    font-size: 15px;
    color: var(--text-secondary);
  }

  @media (max-width: 768px) {
    .exercise-table {
      font-size: 13px;
    }
    .exercise-table th,
    .exercise-table td {
      padding: 8px 6px;
    }
  }
</style>
