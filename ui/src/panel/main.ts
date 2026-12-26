import { mount } from 'svelte';
import '../lib/theme.css';
import '../lib/theme-anvil.css';
import '../lib/theme-drake.css';
import '../lib/theme-greys.css';
import '../lib/theme-origin.css';
import '../lib/setup.css';
import '../lib/tablet.css';
import '../lib/hyperspace.css';
import { onTablet } from '../lib/backend';
import App from './App.svelte';
import Tablet from './Tablet.svelte';

export default mount(onTablet ? Tablet : App, { target: document.getElementById('app')! });
