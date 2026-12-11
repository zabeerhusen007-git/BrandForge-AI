import { defineTheme } from '@astryxdesign/core/theme';
import { neutralTheme } from '@astryxdesign/theme-neutral/built';

export const brandForgeTheme = defineTheme({
  extends: neutralTheme,
  name: 'brandforge',
  motion: {
    tempo: 1.0,
    character: 'expressive',
  },
  tokens: {
    '--color-accent': ['#c87046', '#e08b63'],
    '--color-background-body': ['#F7F6F2', '#0A0A0A'],
    '--color-background-surface': ['#F7F6F2', '#111113'],
    '--color-background-card': ['#FCFBF8', '#141416'],
    '--color-background-wash': ['#ECEAE2', '#1C1C1F'],
    '--radius-container': '8px',
    '--radius-element': '6px',
  },
});
