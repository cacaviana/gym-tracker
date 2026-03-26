<script lang="ts">
  import { onMount } from 'svelte';
  import {
    getStats,
    getMuscleBalance,
    getLatestSession,
    type Stats,
    type MuscleBalance,
    type WorkoutSession
  } from '$lib/api';

  let stats = $state<Stats | null>(null);
  let muscleBalance = $state<MuscleBalance | null>(null);
  let latestSession = $state<WorkoutSession | null>(null);
  let loading = $state(true);
  let error = $state<string | null>(null);

  const muscleLabels: Record<string, string> = {
    peito: 'Peito',
    costas: 'Costas',
    ombros: 'Ombros',
    biceps: 'Biceps',
    triceps: 'Triceps',
    pernas: 'Pernas',
    core: 'Core',
  };

  function statusBadgeClass(status: string): string {
    if (status === 'em dia') return 'badge badge--green';
    if (status === 'devendo') return 'badge badge--red';
    if (status === 'nunca treinou') return 'badge badge--orange';
    return 'badge badge--blue';
  }

  function statusLabel(status: string): string {
    if (status === 'em dia') return 'Em dia';
    if (status === 'devendo') return 'Devendo';
    if (status === 'nunca treinou') return 'Nunca treinou';
    return status;
  }

  function formatDate(dateStr: string | null): string {
    if (!dateStr) return '--';
    const d = new Date(dateStr);
    return d.toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    });
  }

  function formatDuration(minutes: number | null): string {
    if (minutes == null) return '--';
    if (minutes < 60) return `${Math.round(minutes)} min`;
    const h = Math.floor(minutes / 60);
    const m = Math.round(minutes % 60);
    return `${h}h ${m}min`;
  }

  onMount(async () => {
    try {
      const [statsRes, balanceRes, latestRes] = await Promise.allSettled([
        getStats(),
        getMuscleBalance(),
        getLatestSession(),
      ]);

      if (statsRes.status === 'fulfilled') stats = statsRes.value;
      if (balanceRes.status === 'fulfilled') muscleBalance = balanceRes.value;
      if (latestRes.status === 'fulfilled') latestSession = latestRes.value;
    } catch (e: any) {
      error = e.message || 'Erro ao carregar dados.';
    } finally {
      loading = false;
    }
  });
</script>

<!-- Hero Section -->
<section class="hero">
  <div class="hero__inner">
    <p class="hero__eyebrow">GymTracker + Petra IA</p>
    <h1 class="hero__title">Seu treino inteligente<br />comeca aqui.</h1>
    <p class="hero__subtitle">
      Acompanhe seus treinos, monitore seu progresso e receba orientacoes
      personalizadas do seu Personal Trainer com IA.
    </p>
    <a href="/treino" class="btn btn--primary btn--lg hero__cta">
      Iniciar Treino
    </a>
  </div>
</section>

{#if loading}
  <div class="page">
    <div class="loading-state">
      <p class="loading-text anim-pulse">Carregando<span class="loading-dots"></span></p>
    </div>
  </div>
{:else if error}
  <div class="page">
    <div class="card error-card">
      <h3>Ops, algo deu errado</h3>
      <p>{error}</p>
    </div>
  </div>
{:else}
  <div class="page">

    <!-- Stats Cards -->
    <section class="dashboard-section anim-up">
      <h2 class="section-title">Visao Geral</h2>
      <div class="grid-4">
        <div class="card card--flat stat-card">
          <div class="stat-card__value">{stats?.total_sessions ?? 0}</div>
          <div class="stat-card__label">Total Treinos</div>
        </div>
        <div class="card card--flat stat-card">
          <div class="stat-card__value">
            {stats?.avg_duration_minutes != null
              ? `${Math.round(stats.avg_duration_minutes)}m`
              : '--'}
          </div>
          <div class="stat-card__label">Duracao Media</div>
        </div>
        <div class="card card--flat stat-card">
          <div class="stat-card__value">
            {stats?.avg_rest_time_seconds != null
              ? `${Math.round(stats.avg_rest_time_seconds)}s`
              : '--'}
          </div>
          <div class="stat-card__label">Descanso Medio</div>
        </div>
        <div class="card card--flat stat-card">
          <div class="stat-card__value">{stats?.sessions_this_week ?? 0}</div>
          <div class="stat-card__label">Treinos esta Semana</div>
        </div>
      </div>
    </section>

    <!-- Muscle Balance -->
    {#if muscleBalance}
      <section class="dashboard-section anim-up" style="animation-delay: .1s;">
        <h2 class="section-title">Balanco Muscular</h2>
        <div class="card">
          <div class="muscle-grid">
            {#each Object.entries(muscleBalance) as [group, info]}
              <div class="muscle-balance-item">
                <span class="muscle-tag muscle-{group}">
                  {muscleLabels[group] ?? group}
                </span>
                <span class={statusBadgeClass(info.status)}>
                  {statusLabel(info.status)}
                </span>
                {#if info.last_trained}
                  <span class="muscle-balance-meta">
                    Ultimo: {formatDate(info.last_trained)}
                  </span>
                {/if}
                <span class="muscle-balance-meta">
                  {info.times_trained}x treinado
                </span>
              </div>
            {/each}
          </div>
        </div>
      </section>
    {/if}

    <!-- Bottom Grid: Latest Workout + AI Suggestion -->
    <div class="grid-2 dashboard-bottom" style="animation-delay: .2s;">

      <!-- Last Workout -->
      <section class="anim-up" style="animation-delay: .2s;">
        <h2 class="section-title">Ultimo Treino</h2>
        {#if latestSession}
          <div class="card">
            <div class="last-workout__header">
              <span class="badge badge--blue">{latestSession.location}</span>
              <span class="last-workout__date">{formatDate(latestSession.date)}</span>
            </div>
            <div class="last-workout__stats">
              <div class="last-workout__stat">
                <span class="last-workout__stat-value">
                  {formatDuration(latestSession.total_duration_minutes)}
                </span>
                <span class="last-workout__stat-label">Duracao</span>
              </div>
              <div class="last-workout__stat">
                <span class="last-workout__stat-value">
                  {latestSession.exercises?.length ?? 0}
                </span>
                <span class="last-workout__stat-label">Exercicios</span>
              </div>
            </div>
            {#if latestSession.exercises && latestSession.exercises.length > 0}
              <div class="last-workout__exercises">
                {#each latestSession.exercises.slice(0, 4) as ex}
                  <div class="last-workout__exercise-row">
                    <span class="last-workout__exercise-name">{ex.exercise_name ?? `Exercicio #${ex.exercise_id}`}</span>
                    <span class="last-workout__exercise-detail">
                      {ex.sets_completed}x{ex.reps} &middot; {ex.weight_lbs}lbs
                    </span>
                  </div>
                {/each}
                {#if latestSession.exercises.length > 4}
                  <p class="last-workout__more">
                    +{latestSession.exercises.length - 4} exercicio(s)
                  </p>
                {/if}
              </div>
            {/if}
          </div>
        {:else}
          <div class="card card--flat">
            <p class="empty-text">Nenhum treino registrado ainda. Comece agora!</p>
          </div>
        {/if}
      </section>

      <!-- AI Suggestion -->
      <section class="anim-up" style="animation-delay: .3s;">
        <h2 class="section-title">Personal Trainer IA</h2>
        <div class="card card--dark ai-card">
          <div class="ai-card__icon">
            <svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" width="40" height="40">
              <circle cx="16" cy="16" r="14" stroke="#68A0CC" stroke-width="1.5" fill="none"/>
              <circle cx="16" cy="16" r="6" fill="#3578B0" opacity="0.5"/>
              <circle cx="16" cy="16" r="2.5" fill="#A5C8E4"/>
              <line x1="16" y1="2" x2="16" y2="8" stroke="#68A0CC" stroke-width="1.2"/>
              <line x1="16" y1="24" x2="16" y2="30" stroke="#68A0CC" stroke-width="1.2"/>
              <line x1="2" y1="16" x2="8" y2="16" stroke="#68A0CC" stroke-width="1.2"/>
              <line x1="24" y1="16" x2="30" y2="16" stroke="#68A0CC" stroke-width="1.2"/>
            </svg>
          </div>
          <h3 class="ai-card__title">Pergunte ao seu Personal Trainer IA</h3>
          <p class="ai-card__text">
            Receba sugestoes de treino, dicas de forma, ajustes de carga e muito mais.
            Powered by Petra IA.
          </p>
          <a href="/treino" class="btn btn--primary btn--full ai-card__btn">
            Comecar Conversa
          </a>
        </div>
      </section>

    </div>

  </div>
{/if}

<style>
  /* ── Hero ── */
  .hero {
    background: var(--grad-dark);
    padding: 60px 40px;
    color: var(--text-on-dark);
    margin-bottom: 40px;
  }

  .hero__inner {
    max-width: 1200px;
    margin: 0 auto;
  }

  .hero__eyebrow {
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--petra-pale);
    margin-bottom: 16px;
  }

  .hero__title {
    font-size: 48px;
    font-weight: 500;
    line-height: 1.1;
    letter-spacing: -0.02em;
    color: #fff;
    margin-bottom: 16px;
  }

  .hero__subtitle {
    font-size: 18px;
    font-weight: 300;
    color: var(--text-on-dark-s);
    max-width: 540px;
    line-height: 1.7;
    margin-bottom: 32px;
  }

  .hero__cta {
    font-size: 18px;
  }

  /* ── Dashboard Sections ── */
  .dashboard-section {
    margin-bottom: 40px;
  }

  .section-title {
    font-size: 22px;
    font-weight: 500;
    color: var(--text-primary);
    margin-bottom: 16px;
  }

  .dashboard-bottom {
    margin-bottom: 40px;
  }

  /* ── Loading ── */
  .loading-state {
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 80px 20px;
  }

  .loading-text {
    font-size: 20px;
    font-weight: 400;
    color: var(--text-muted);
  }

  /* ── Error ── */
  .error-card {
    border-color: rgba(184, 50, 50, 0.2);
    background: rgba(184, 50, 50, 0.05);
  }

  .error-card h3 {
    color: var(--accent-red);
    margin-bottom: 8px;
  }

  /* ── Muscle Balance ── */
  .muscle-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 16px;
  }

  .muscle-balance-item {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    padding: 12px 16px;
    border-radius: var(--r-md);
    background: var(--bg-card-alt);
    border: 1px solid var(--border-teal);
  }

  .muscle-balance-meta {
    font-size: 12px;
    color: var(--text-muted);
    font-weight: 400;
  }

  /* ── Last Workout ── */
  .last-workout__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 20px;
  }

  .last-workout__date {
    font-size: 14px;
    color: var(--text-muted);
    font-weight: 400;
  }

  .last-workout__stats {
    display: flex;
    gap: 32px;
    margin-bottom: 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border-teal);
  }

  .last-workout__stat {
    display: flex;
    flex-direction: column;
  }

  .last-workout__stat-value {
    font-size: 24px;
    font-weight: 600;
    background: var(--grad-text);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }

  .last-workout__stat-label {
    font-size: 13px;
    color: var(--text-muted);
    font-weight: 400;
  }

  .last-workout__exercises {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .last-workout__exercise-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 0;
  }

  .last-workout__exercise-name {
    font-size: 15px;
    font-weight: 500;
    color: var(--text-primary);
  }

  .last-workout__exercise-detail {
    font-size: 14px;
    color: var(--text-muted);
    font-weight: 400;
    font-variant-numeric: tabular-nums;
  }

  .last-workout__more {
    font-size: 13px;
    color: var(--text-ghost);
    margin-top: 4px;
  }

  .empty-text {
    font-size: 16px;
    color: var(--text-ghost);
    text-align: center;
    padding: 24px 0;
  }

  /* ── AI Card ── */
  .ai-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 40px 28px;
  }

  .ai-card__icon {
    margin-bottom: 20px;
    opacity: 0.9;
  }

  .ai-card__title {
    font-size: 22px;
    font-weight: 500;
    color: var(--text-on-dark);
    margin-bottom: 12px;
  }

  .ai-card__text {
    font-size: 15px;
    font-weight: 300;
    color: var(--text-on-dark-s);
    line-height: 1.7;
    margin-bottom: 28px;
    max-width: 360px;
  }

  .ai-card__btn {
    max-width: 280px;
  }

  /* ── Responsive ── */
  @media (max-width: 768px) {
    .hero {
      padding: 40px 20px;
    }

    .hero__title {
      font-size: 32px;
    }

    .hero__subtitle {
      font-size: 16px;
    }

    .muscle-grid {
      grid-template-columns: 1fr;
    }

    .last-workout__stats {
      gap: 20px;
    }
  }
</style>
