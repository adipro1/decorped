// Svelte transitions for the game: short, eased, and switched off when the player prefers reduced motion.
import { cubicOut, backOut } from 'svelte/easing';
import type { TransitionConfig } from 'svelte/transition';

export function prefersReducedMotion(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}

interface Options {
  delay?: number;
  duration?: number;
}

/** Fades in while rising a few pixels: used for screens and new blocks of content. */
export function rise(
  _node: Element,
  { delay = 0, duration = 360 }: Options = {},
): TransitionConfig {
  if (prefersReducedMotion()) return { duration: 0 };
  return {
    delay,
    duration,
    easing: cubicOut,
    css: (t, u) => `opacity:${t};transform:translateY(${u * 10}px)`,
  };
}

/** Flips a hint tile into view, like a card turning over. */
export function flip(
  _node: Element,
  { delay = 0, duration = 460 }: Options = {},
): TransitionConfig {
  if (prefersReducedMotion()) return { duration: 0 };
  return {
    delay,
    duration,
    easing: cubicOut,
    css: (t, u) =>
      `opacity:${Math.min(1, t * 2.5)};transform:perspective(500px) rotateX(${u * -92}deg)`,
  };
}

/** Pops in with a tiny overshoot: used for check marks and dots. */
export function pop(_node: Element, { delay = 0, duration = 300 }: Options = {}): TransitionConfig {
  if (prefersReducedMotion()) return { duration: 0 };
  return {
    delay,
    duration,
    easing: backOut,
    css: (t) => `opacity:${t};transform:scale(${0.6 + 0.4 * t})`,
  };
}

/** Grows a bar from the left: used for the guess distribution in stats. */
export function grow(
  _node: Element,
  { delay = 0, duration = 600 }: Options = {},
): TransitionConfig {
  if (prefersReducedMotion()) return { duration: 0 };
  return {
    delay,
    duration,
    easing: cubicOut,
    css: (t) => `transform:scaleX(${t});transform-origin:left`,
  };
}
