import { mount } from 'svelte';
import '../lib/theme.css';
import '../lib/theme-anvil.css';
import '../lib/theme-drake.css';
import '../lib/hyperspace.css';
import App from './App.svelte';

export default mount(App, { target: document.getElementById('app')! });
