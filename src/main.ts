// Entry point: loads styles and mounts the Svelte app in #app.
import { mount } from 'svelte';
import './style.css';
import App from './ui/App.svelte';

const target = document.querySelector<HTMLElement>('#app');
if (target) mount(App, { target });
