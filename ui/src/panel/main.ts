import { mount } from 'svelte';
import '../lib/theme.css';
import '../lib/theme-anvil.css';
import App from './App.svelte';

// Draft of the Anvil theme, for review only: `?theme=anvil` in the development server.
if (import.meta.env.DEV) {
  const theme = new URLSearchParams(location.search).get('theme');
  if (theme) document.documentElement.dataset.theme = theme;
}

export default mount(App, { target: document.getElementById('app')! });
