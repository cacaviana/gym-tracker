<script lang="ts">
  import '../app.css';
  import { page } from '$app/stores';

  let { children } = $props();

  const navItems = [
    { href: '/', label: 'Dashboard', icon: '📊' },
    { href: '/treino', label: 'Treino', icon: '🏋️' },
    { href: '/historico', label: 'Histórico', icon: '📅' },
    { href: '/config', label: 'Config', icon: '⚙️' },
  ];
</script>

<svelte:head>
  <title>GymTracker — Personal Trainer IA</title>
</svelte:head>

<nav class="nav">
  <a class="nav__brand" href="/">
    <svg viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="2" y="10" width="24" height="8" rx="2" fill="#3578B0" opacity="0.3"/>
      <rect x="8" y="6" width="4" height="16" rx="1" fill="#68A0CC"/>
      <rect x="16" y="6" width="4" height="16" rx="1" fill="#68A0CC"/>
      <rect x="5" y="8" width="3" height="12" rx="1" fill="#3578B0"/>
      <rect x="20" y="8" width="3" height="12" rx="1" fill="#3578B0"/>
      <rect x="1" y="10" width="4" height="8" rx="1.5" fill="#A5C8E4"/>
      <rect x="23" y="10" width="4" height="8" rx="1.5" fill="#A5C8E4"/>
    </svg>
    GYMTRACKER
  </a>
  {#each navItems as item}
    <a href={item.href} class:active={$page.url.pathname === item.href}>
      {item.icon} {item.label}
    </a>
  {/each}
</nav>

<main>
  {@render children()}
</main>

<style>
  main {
    min-height: calc(100vh - 60px);
  }
</style>
