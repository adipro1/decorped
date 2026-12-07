// Entry point: loads styles and starts the game in #app.
import './style.css';
import { startApp } from './ui/screens';

const root = document.querySelector<HTMLElement>('#app');
if (root) startApp(root);
