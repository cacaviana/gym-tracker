<script lang="ts">
  import { onMount } from 'svelte';
  import { chatWithAI } from '$lib/api';

  const STORAGE_KEY = 'gymtracker_settings';

  let provider = $state<'anthropic' | 'openai'>('anthropic');
  let apiKey = $state('');
  let userName = $state('');
  let showKey = $state(false);
  let testResult = $state<string | null>(null);
  let testing = $state(false);
  let saveMessage = $state<string | null>(null);

  function loadSettings() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const data = JSON.parse(raw);
        provider = data.provider || 'anthropic';
        apiKey = data.apiKey || '';
        userName = data.userName || '';
      }
    } catch (e) {
      console.error('Failed to load settings:', e);
    }
  }

  function saveSettings() {
    try {
      const data = { provider, apiKey, userName };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
      saveMessage = 'Configuracoes salvas com sucesso!';
      setTimeout(() => {
        saveMessage = null;
      }, 3000);
    } catch (e) {
      console.error('Failed to save settings:', e);
      saveMessage = 'Erro ao salvar configuracoes.';
    }
  }

  async function testConnection() {
    if (!apiKey.trim()) {
      testResult = 'Por favor, insira uma API Key antes de testar.';
      return;
    }

    testing = true;
    testResult = null;

    try {
      const response = await chatWithAI({
        message: 'Responda apenas com: "Conexao OK! Estou funcionando."',
        provider,
        api_key: apiKey,
      });
      testResult = `Sucesso! Resposta: ${response.response}`;
    } catch (e) {
      testResult = `Erro na conexao: ${e instanceof Error ? e.message : 'Falha desconhecida'}`;
    } finally {
      testing = false;
    }
  }

  function toggleShowKey() {
    showKey = !showKey;
  }

  onMount(() => {
    loadSettings();
  });
</script>

<div class="page">
  <h1 class="page-title">Configuracoes</h1>
  <p class="page-subtitle">Gerencie seu perfil, provedor de IA e equipamentos disponiveis.</p>

  <div class="config-sections">
    <!-- AI Provider Section -->
    <div class="card config-section">
      <h3 class="config-section__title">🤖 Provedor de IA</h3>
      <p class="config-section__desc">
        Escolha qual modelo de IA sera usado como seu personal trainer virtual.
      </p>

      <div class="provider-options">
        <label class="provider-option" class:selected={provider === 'anthropic'}>
          <input
            type="radio"
            name="provider"
            value="anthropic"
            bind:group={provider}
          />
          <div class="provider-option__content">
            <span class="provider-option__name">Anthropic (Claude)</span>
            <span class="provider-option__desc">Recomendado para conversas naturais e conselhos detalhados.</span>
          </div>
        </label>

        <label class="provider-option" class:selected={provider === 'openai'}>
          <input
            type="radio"
            name="provider"
            value="openai"
            bind:group={provider}
          />
          <div class="provider-option__content">
            <span class="provider-option__name">OpenAI (GPT-4)</span>
            <span class="provider-option__desc">Alternativa robusta com ampla base de conhecimento.</span>
          </div>
        </label>
      </div>

      <div style="margin-top: 24px;">
        <label class="input-label" for="apiKey">API Key</label>
        <div class="key-input-wrapper">
          {#if showKey}
            <input
              id="apiKey"
              type="text"
              class="input"
              placeholder="sk-..."
              bind:value={apiKey}
              style="padding-right: 80px;"
            />
          {:else}
            <input
              id="apiKey"
              type="password"
              class="input"
              placeholder="sk-..."
              bind:value={apiKey}
              style="padding-right: 80px;"
            />
          {/if}
          <button
            type="button"
            class="key-toggle"
            onclick={toggleShowKey}
          >
            {showKey ? '🙈 Ocultar' : '👁 Mostrar'}
          </button>
        </div>
        <p class="input-hint">
          Sua chave e armazenada apenas localmente no navegador.
        </p>
      </div>

      <div style="margin-top: 20px; display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
        <button
          class="btn btn--ghost"
          onclick={testConnection}
          disabled={testing}
        >
          {#if testing}
            <span class="loading-dots">Testando</span>
          {:else}
            🔌 Testar Conexao
          {/if}
        </button>

        {#if testResult}
          <span class="test-result" class:test-success={testResult.startsWith('Sucesso')} class:test-error={!testResult.startsWith('Sucesso')}>
            {testResult}
          </span>
        {/if}
      </div>
    </div>

    <!-- Profile Section -->
    <div class="card config-section">
      <h3 class="config-section__title">👤 Perfil</h3>
      <p class="config-section__desc">
        Personalize sua experiencia com o GymTracker.
      </p>

      <div style="margin-top: 16px;">
        <label class="input-label" for="userName">Nome</label>
        <input
          id="userName"
          type="text"
          class="input"
          placeholder="Seu nome"
          bind:value={userName}
        />
      </div>

      <div style="margin-top: 24px; display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
        <button class="btn btn--primary" onclick={saveSettings}>
          Salvar Configuracoes
        </button>

        {#if saveMessage}
          <span class="save-message">{saveMessage}</span>
        {/if}
      </div>
    </div>

    <!-- Equipment Section -->
    <div class="card config-section">
      <h3 class="config-section__title">🏠 Equipamentos Disponiveis</h3>
      <p class="config-section__desc">
        Veja os equipamentos configurados para cada local de treino.
      </p>

      <div class="grid-2" style="margin-top: 20px;">
        <div class="equipment-card">
          <div class="equipment-card__header">
            <span class="equipment-card__icon">🏠</span>
            <h4>Casa</h4>
          </div>
          <ul class="equipment-list">
            <li>
              <span class="badge badge--teal">Halteres</span>
              15, 20, 25 lbs
            </li>
            <li>
              <span class="badge badge--teal">Banco</span>
              Ajustavel
            </li>
          </ul>
        </div>

        <div class="equipment-card">
          <div class="equipment-card__header">
            <span class="equipment-card__icon">🏋️</span>
            <h4>Academia</h4>
          </div>
          <ul class="equipment-list">
            <li>
              <span class="badge badge--blue">Completo</span>
              Equipamento completo
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</div>

<style>
  .config-sections {
    display: flex;
    flex-direction: column;
    gap: 24px;
  }

  .config-section {
    padding: 32px;
  }

  .config-section__title {
    font-size: 22px;
    font-weight: 500;
    margin-bottom: 8px;
  }

  .config-section__desc {
    font-size: 15px;
    color: var(--text-muted);
    margin-bottom: 4px;
  }

  .provider-options {
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-top: 20px;
  }

  .provider-option {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 18px 20px;
    border: 2px solid var(--border-teal);
    border-radius: var(--r-md);
    cursor: pointer;
    transition: all 0.2s;
    background: var(--bg-card-alt);
  }

  .provider-option:hover {
    border-color: var(--petra-light);
    background: var(--bg-section);
  }

  .provider-option.selected {
    border-color: var(--petra-steel);
    background: rgba(53, 120, 176, 0.06);
    box-shadow: 0 0 0 3px rgba(53, 120, 176, 0.1);
  }

  .provider-option input[type='radio'] {
    margin-top: 3px;
    accent-color: var(--petra-steel);
    width: 18px;
    height: 18px;
    flex-shrink: 0;
  }

  .provider-option__content {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .provider-option__name {
    font-size: 16px;
    font-weight: 500;
    color: var(--text-primary);
  }

  .provider-option__desc {
    font-size: 14px;
    color: var(--text-muted);
    line-height: 1.5;
  }

  .key-input-wrapper {
    position: relative;
  }

  .key-toggle {
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    background: none;
    border: none;
    cursor: pointer;
    font-size: 13px;
    color: var(--text-muted);
    padding: 6px 10px;
    border-radius: var(--r-sm);
    transition: background 0.15s;
    font-family: var(--font);
  }

  .key-toggle:hover {
    background: var(--bg-teal-deep);
    color: var(--text-primary);
  }

  .input-hint {
    font-size: 13px;
    color: var(--text-ghost);
    margin-top: 6px;
  }

  .test-result {
    font-size: 14px;
    font-weight: 400;
    max-width: 400px;
    line-height: 1.5;
  }

  .test-success {
    color: var(--accent-green);
  }

  .test-error {
    color: var(--accent-red);
  }

  .save-message {
    font-size: 14px;
    font-weight: 500;
    color: var(--accent-green);
    animation: fadeIn 0.3s ease;
  }

  .equipment-card {
    background: var(--bg-card-alt);
    border: 1px solid var(--border-teal);
    border-radius: var(--r-md);
    padding: 20px;
  }

  .equipment-card__header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
  }

  .equipment-card__icon {
    font-size: 24px;
  }

  .equipment-card__header h4 {
    font-size: 18px;
    font-weight: 500;
  }

  .equipment-list {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .equipment-list li {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 15px;
    color: var(--text-secondary);
  }

  @media (max-width: 768px) {
    .config-section {
      padding: 20px;
    }

    .test-result {
      max-width: 100%;
    }
  }
</style>
