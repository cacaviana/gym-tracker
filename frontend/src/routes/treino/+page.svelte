<script lang="ts">
  import { onMount } from 'svelte';
  import {
    getExercises,
    startSession,
    finishSession,
    logExercise,
    chatWithAI,
    type Exercise,
    type WorkoutSession
  } from '$lib/api';
  import { formatTime, muscleGroups } from '$lib/stores/workout';

  // ── Phase & Location ──
  let phase = $state<'select' | 'workout' | 'finished'>('select');
  let location = $state<'casa' | 'academia' | null>(null);
  let exercises = $state<Exercise[]>([]);
  let session = $state<WorkoutSession | null>(null);
  let completedExercises = $state<Set<number>>(new Set());

  // ── Timers ──
  let workoutSeconds = $state(0);
  let restSeconds = $state(0);
  let isResting = $state(false);
  let workoutInterval: ReturnType<typeof setInterval> | null = null;
  let restInterval: ReturnType<typeof setInterval> | null = null;

  // ── Exercise logging modal ──
  let showModal = $state(false);
  let selectedExercise = $state<Exercise | null>(null);
  let logSets = $state(3);
  let logReps = $state(12);
  let logWeight = $state(15);
  let logFormRating = $state(3);
  let logNotes = $state('');
  let logLoading = $state(false);

  // ── Chat ──
  let chatMessages = $state<Array<{ role: 'user' | 'assistant'; content: string }>>([]);
  let chatInput = $state('');
  let chatLoading = $state(false);
  let chatMessagesEl: HTMLDivElement | undefined = $state(undefined);

  // ── Finish summary ──
  let finishedSession = $state<WorkoutSession | null>(null);

  // ── Derived ──
  let completedCount = $derived(completedExercises.size);
  let totalCount = $derived(exercises.length);
  let progressPercent = $derived(totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0);

  // ── AI Settings from localStorage ──
  let aiProvider = $state<'anthropic' | 'openai'>('anthropic');
  let aiApiKey = $state('');

  onMount(() => {
    try {
      const stored = localStorage.getItem('gymtracker_settings');
      if (stored) {
        const s = JSON.parse(stored);
        aiProvider = s.provider || 'anthropic';
        aiApiKey = s.apiKey || '';
      }
    } catch {
      // ignore
    }

    return () => {
      clearWorkoutTimer();
      clearRestTimer();
    };
  });

  // ── Workout timer effect ──
  $effect(() => {
    if (phase === 'workout') {
      workoutInterval = setInterval(() => {
        workoutSeconds += 1;
      }, 1000);
    }
    return () => {
      if (workoutInterval) {
        clearInterval(workoutInterval);
        workoutInterval = null;
      }
    };
  });

  // ── Rest timer effect ──
  $effect(() => {
    if (isResting) {
      restInterval = setInterval(() => {
        restSeconds += 1;
      }, 1000);
    }
    return () => {
      if (restInterval) {
        clearInterval(restInterval);
        restInterval = null;
      }
    };
  });

  // ── Auto-scroll chat ──
  $effect(() => {
    // Access chatMessages.length to track changes
    if (chatMessages.length && chatMessagesEl) {
      chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
    }
  });

  function clearWorkoutTimer() {
    if (workoutInterval) {
      clearInterval(workoutInterval);
      workoutInterval = null;
    }
  }

  function clearRestTimer() {
    if (restInterval) {
      clearInterval(restInterval);
      restInterval = null;
    }
  }

  // ── Select Location & Start Workout ──
  async function selectLocation(loc: 'casa' | 'academia') {
    location = loc;
    try {
      const [fetchedExercises, newSession] = await Promise.all([
        getExercises(loc),
        startSession(loc)
      ]);
      exercises = fetchedExercises;
      session = newSession;
      phase = 'workout';
      workoutSeconds = 0;
      completedExercises = new Set();

      // Send greeting to AI
      const greeting = `Estou começando meu treino de ${loc === 'casa' ? 'casa' : 'academia'}. Quais exercícios você recomenda hoje?`;
      sendChatMessage(greeting);
    } catch (err) {
      console.error('Error starting workout:', err);
      alert('Erro ao iniciar treino. Verifique se o servidor está rodando.');
      location = null;
    }
  }

  // ── Open exercise modal ──
  function openExerciseModal(exercise: Exercise) {
    selectedExercise = exercise;
    logSets = 3;
    logReps = 12;
    logWeight = location === 'casa' ? 15 : 20;
    logFormRating = 3;
    logNotes = '';
    showModal = true;
  }

  // ── Close modal ──
  function closeModal() {
    showModal = false;
    selectedExercise = null;
  }

  // ── Register exercise ──
  async function registerExercise() {
    if (!session || !selectedExercise) return;
    logLoading = true;
    try {
      await logExercise(session.id, {
        exercise_id: selectedExercise.id,
        sets_completed: logSets,
        reps: logReps,
        weight_lbs: logWeight,
        rest_time_seconds: restSeconds,
        form_rating: logFormRating,
        notes: logNotes
      });
      completedExercises = new Set([...completedExercises, selectedExercise.id]);
      closeModal();
      startRestTimer();
    } catch (err) {
      console.error('Error logging exercise:', err);
      alert('Erro ao registrar exercício.');
    } finally {
      logLoading = false;
    }
  }

  // ── Rest timer controls ──
  function startRestTimer() {
    restSeconds = 0;
    isResting = true;
  }

  function stopRestTimer() {
    isResting = false;
    restSeconds = 0;
  }

  // ── Finish workout ──
  async function handleFinish() {
    if (!session) return;
    if (!confirm('Finalizar o treino?')) return;
    try {
      const finished = await finishSession(session.id);
      finishedSession = finished;
      phase = 'finished';
      isResting = false;
      clearWorkoutTimer();
      clearRestTimer();
    } catch (err) {
      console.error('Error finishing session:', err);
      alert('Erro ao finalizar treino.');
    }
  }

  // ── Start new workout ──
  function startNewWorkout() {
    phase = 'select';
    location = null;
    session = null;
    exercises = [];
    completedExercises = new Set();
    workoutSeconds = 0;
    restSeconds = 0;
    isResting = false;
    chatMessages = [];
    chatInput = '';
    finishedSession = null;
  }

  // ── Chat ──
  async function sendChatMessage(message: string) {
    if (!message.trim()) return;
    chatMessages = [...chatMessages, { role: 'user', content: message.trim() }];
    chatInput = '';
    chatLoading = true;
    try {
      const res = await chatWithAI({
        message: message.trim(),
        session_id: session?.id,
        provider: aiProvider,
        api_key: aiApiKey
      });
      chatMessages = [...chatMessages, { role: 'assistant', content: res.response }];
    } catch (err: any) {
      chatMessages = [
        ...chatMessages,
        {
          role: 'assistant',
          content: `Erro ao conectar com IA: ${err.message || 'Verifique sua API key nas configurações.'}`
        }
      ];
    } finally {
      chatLoading = false;
    }
  }

  function handleChatKeydown(e: KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage(chatInput);
    }
  }

  function getMuscleIcon(group: string): string {
    return muscleGroups[group]?.icon || '💪';
  }

  function getMuscleLabel(group: string): string {
    return muscleGroups[group]?.label || group;
  }
</script>

<div class="page">
  <!-- ═══════ PHASE 1: Location Selection ═══════ -->
  {#if phase === 'select'}
    <div class="anim-up">
      <h1 class="page-title">Novo Treino</h1>
      <p class="page-subtitle">Onde você vai treinar hoje?</p>

      <div class="location-selector">
        <button
          class="location-option"
          class:selected={location === 'casa'}
          onclick={() => selectLocation('casa')}
        >
          <div class="location-option__icon">🏠</div>
          <div class="location-option__title">Treino em Casa</div>
          <div class="location-option__desc">Halteres 15, 20, 25 lbs + Banco</div>
        </button>

        <button
          class="location-option"
          class:selected={location === 'academia'}
          onclick={() => selectLocation('academia')}
        >
          <div class="location-option__icon">🏋️</div>
          <div class="location-option__title">Academia</div>
          <div class="location-option__desc">Equipamento completo</div>
        </button>
      </div>
    </div>
  {/if}

  <!-- ═══════ PHASE 2: Active Workout ═══════ -->
  {#if phase === 'workout'}
    <div class="workout-layout anim-up">
      <!-- ── Left Column: Workout ── -->
      <div class="workout-col">
        <!-- Workout Timer -->
        <div class="card" style="margin-bottom: 20px; text-align: center;">
          <div class="timer-label">Tempo de Treino</div>
          <div class="timer-display timer-display--large">{formatTime(workoutSeconds)}</div>
        </div>

        <!-- Rest Timer -->
        {#if isResting}
          <div class="card" style="margin-bottom: 20px; text-align: center;">
            <div class="timer-label">Descanso</div>
            <div class="timer-display timer-display--rest">{formatTime(restSeconds)}</div>
            <button class="btn btn--ghost btn--sm" style="margin-top: 12px;" onclick={stopRestTimer}>
              Parar Descanso
            </button>
          </div>
        {/if}

        <!-- Progress Bar -->
        <div class="card" style="margin-bottom: 20px;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <span style="font-size: 15px; font-weight: 500; color: var(--text-secondary);">Progresso</span>
            <span class="badge badge--blue">{completedCount}/{totalCount} exercícios</span>
          </div>
          <div class="progress-bar">
            <div class="progress-bar__fill" style="width: {progressPercent}%"></div>
          </div>
        </div>

        <!-- Exercise List -->
        <div class="card" style="padding: 0; margin-bottom: 20px;">
          <div style="padding: 20px 24px 12px;">
            <h3>Exercícios — {location === 'casa' ? 'Casa' : 'Academia'}</h3>
          </div>
          {#if exercises.length === 0}
            <div style="padding: 24px; text-align: center; color: var(--text-muted);">
              Nenhum exercício encontrado para esta localização.
            </div>
          {:else}
            {#each exercises as exercise (exercise.id)}
              <button
                class="exercise-item"
                style="width: 100%; text-align: left; background: none; border: none; border-bottom: 1px solid var(--border-teal); font-family: var(--font);"
                onclick={() => openExerciseModal(exercise)}
              >
                <div class="exercise-item__icon">
                  {getMuscleIcon(exercise.muscle_group)}
                </div>
                <div class="exercise-item__info">
                  <div class="exercise-item__name">{exercise.name}</div>
                  <div class="exercise-item__muscle">{getMuscleLabel(exercise.muscle_group)}</div>
                </div>
                <div class="exercise-item__check" class:done={completedExercises.has(exercise.id)}>
                  {#if completedExercises.has(exercise.id)}
                    ✓
                  {/if}
                </div>
              </button>
            {/each}
          {/if}
        </div>

        <!-- Rest Timer Button (when not resting) -->
        {#if !isResting}
          <button class="btn btn--teal btn--full" style="margin-bottom: 16px;" onclick={startRestTimer}>
            ⏱ Descanso
          </button>
        {/if}

        <!-- Finish Button -->
        <button class="btn btn--danger btn--full" onclick={handleFinish}>
          Finalizar Treino
        </button>
      </div>

      <!-- ── Right Column: AI Chat ── -->
      <div class="chat-col">
        <div class="card chat-container" style="padding: 0; height: 100%;">
          <div style="padding: 16px 20px; border-bottom: 1px solid var(--border-teal);">
            <h4 style="margin: 0;">🤖 Personal Trainer IA</h4>
          </div>

          <div class="chat-messages" bind:this={chatMessagesEl}>
            {#each chatMessages as msg (msg)}
              <div class="chat-bubble {msg.role === 'user' ? 'chat-bubble--user' : 'chat-bubble--ai'}">
                {msg.content}
              </div>
            {/each}
            {#if chatLoading}
              <div class="chat-bubble chat-bubble--ai">
                <span class="anim-pulse">Pensando...</span>
              </div>
            {/if}
          </div>

          <div class="chat-input-bar">
            <input
              class="input"
              type="text"
              placeholder="Pergunte ao seu personal..."
              bind:value={chatInput}
              onkeydown={handleChatKeydown}
              disabled={chatLoading}
            />
            <button
              class="btn btn--primary btn--sm"
              onclick={() => sendChatMessage(chatInput)}
              disabled={chatLoading || !chatInput.trim()}
            >
              Enviar
            </button>
          </div>
        </div>
      </div>
    </div>
  {/if}

  <!-- ═══════ PHASE 3: Finished ═══════ -->
  {#if phase === 'finished'}
    <div class="anim-up" style="max-width: 600px; margin: 0 auto; text-align: center;">
      <div style="font-size: 64px; margin-bottom: 16px;">🎉</div>
      <h1 class="page-title">Treino Finalizado!</h1>
      <p class="page-subtitle">Ótimo trabalho! Aqui está o resumo do seu treino.</p>

      <div class="card" style="margin-bottom: 24px; text-align: left;">
        <div class="grid-2" style="gap: 16px;">
          <div class="stat-card">
            <div class="stat-card__value">{formatTime(workoutSeconds)}</div>
            <div class="stat-card__label">Duração Total</div>
          </div>
          <div class="stat-card">
            <div class="stat-card__value">{completedCount}/{totalCount}</div>
            <div class="stat-card__label">Exercícios Feitos</div>
          </div>
        </div>

        {#if finishedSession}
          <div style="margin-top: 20px; padding-top: 20px; border-top: 1px solid var(--border-teal);">
            <div style="display: flex; gap: 12px; flex-wrap: wrap;">
              <span class="badge badge--blue">
                📍 {finishedSession.location === 'casa' ? 'Casa' : 'Academia'}
              </span>
              {#if finishedSession.total_duration_minutes}
                <span class="badge badge--teal">
                  ⏱ {finishedSession.total_duration_minutes} min
                </span>
              {/if}
              <span class="badge badge--green">
                ✓ {completedCount} exercícios
              </span>
            </div>
          </div>
        {/if}
      </div>

      <!-- Completed exercises summary -->
      {#if completedCount > 0}
        <div class="card" style="margin-bottom: 24px; text-align: left;">
          <h4 style="margin-bottom: 16px;">Exercícios Realizados</h4>
          {#each exercises.filter(e => completedExercises.has(e.id)) as exercise (exercise.id)}
            <div style="display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--border-teal);">
              <span style="font-size: 20px;">{getMuscleIcon(exercise.muscle_group)}</span>
              <div>
                <div style="font-weight: 500;">{exercise.name}</div>
                <div style="font-size: 14px; color: var(--text-muted);">{getMuscleLabel(exercise.muscle_group)}</div>
              </div>
              <span class="badge badge--green" style="margin-left: auto;">✓</span>
            </div>
          {/each}
        </div>
      {/if}

      <button class="btn btn--primary btn--lg btn--full" onclick={startNewWorkout}>
        Iniciar Novo Treino
      </button>
    </div>
  {/if}
</div>

<!-- ═══════ Exercise Logging Modal ═══════ -->
{#if showModal && selectedExercise}
  <div class="modal-overlay" onclick={closeModal} role="dialog" aria-modal="true">
    <!-- svelte-ignore a11y_click_events_have_key_events -->
    <div class="modal anim-up" onclick={(e) => e.stopPropagation()}>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h3 style="margin: 0;">{selectedExercise.name}</h3>
        <button
          class="btn btn--ghost btn--sm"
          style="padding: 8px 12px; min-width: auto;"
          onclick={closeModal}
        >
          ✕
        </button>
      </div>

      <div class="badge badge--teal" style="margin-bottom: 20px;">
        {getMuscleIcon(selectedExercise.muscle_group)} {getMuscleLabel(selectedExercise.muscle_group)}
      </div>

      <form onsubmit={(e) => { e.preventDefault(); registerExercise(); }}>
        <!-- Sets -->
        <div style="margin-bottom: 16px;">
          <label class="input-label" for="log-sets">Séries</label>
          <input
            id="log-sets"
            class="input"
            type="number"
            min="1"
            max="10"
            bind:value={logSets}
          />
        </div>

        <!-- Reps -->
        <div style="margin-bottom: 16px;">
          <label class="input-label" for="log-reps">Repetições</label>
          <input
            id="log-reps"
            class="input"
            type="number"
            min="1"
            max="50"
            bind:value={logReps}
          />
        </div>

        <!-- Weight -->
        <div style="margin-bottom: 16px;">
          <label class="input-label" for="log-weight">Peso (lbs)</label>
          {#if location === 'casa'}
            <select id="log-weight" class="input" bind:value={logWeight}>
              <option value={15}>15 lbs</option>
              <option value={20}>20 lbs</option>
              <option value={25}>25 lbs</option>
            </select>
          {:else}
            <input
              id="log-weight"
              class="input"
              type="number"
              min="0"
              step="5"
              bind:value={logWeight}
            />
          {/if}
        </div>

        <!-- Form Rating -->
        <div style="margin-bottom: 16px;">
          <label class="input-label">Qualidade da Forma</label>
          <div class="form-rating">
            {#each [1, 2, 3, 4, 5] as star}
              <button
                type="button"
                class="form-rating__star"
                class:active={logFormRating >= star}
                onclick={() => { logFormRating = star; }}
              >
                ★
              </button>
            {/each}
          </div>
        </div>

        <!-- Notes -->
        <div style="margin-bottom: 20px;">
          <label class="input-label" for="log-notes">Notas</label>
          <input
            id="log-notes"
            class="input"
            type="text"
            placeholder="Observações opcionais..."
            bind:value={logNotes}
          />
        </div>

        <!-- Submit -->
        <button
          type="submit"
          class="btn btn--primary btn--full"
          disabled={logLoading}
        >
          {#if logLoading}
            Registrando...
          {:else}
            Registrar
          {/if}
        </button>
      </form>
    </div>
  </div>
{/if}

<style>
  .workout-layout {
    display: grid;
    grid-template-columns: 3fr 2fr;
    gap: 24px;
    align-items: start;
  }

  .workout-col {
    display: flex;
    flex-direction: column;
  }

  .chat-col {
    position: sticky;
    top: 80px;
    height: calc(100vh - 120px);
  }

  .chat-container {
    display: flex;
    flex-direction: column;
  }

  .chat-messages {
    min-height: 200px;
  }

  /* Ensure exercise buttons look correct */
  .exercise-item {
    cursor: pointer;
  }
  .exercise-item:last-child {
    border-bottom: none !important;
  }

  @media (max-width: 768px) {
    .workout-layout {
      grid-template-columns: 1fr;
    }
    .chat-col {
      position: static;
      height: 500px;
    }
  }
</style>
