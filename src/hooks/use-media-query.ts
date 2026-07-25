// @/hooks/use-media-query.ts
'use client';

import { useState, useEffect } from 'react';

export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(false);

  useEffect(() => {
    const media = window.matchMedia(query);
    if (media.matches !== matches) {
      setMatches(media.matches);
    }
    const listener = () => setMatches(media.matches);
    media.addEventListener('change', listener);
    return () => media.removeEventListener('change', listener);
  }, [matches, query]);

  return matches;
}

export function useBreakpoint() {
  const isXs = useMediaQuery('(max-width: 479px)');
  const isSm = useMediaQuery('(min-width: 480px) and (max-width: 639px)');
  const isMd = useMediaQuery('(min-width: 640px) and (max-width: 767px)');
  const isLg = useMediaQuery('(min-width: 768px) and (max-width: 1023px)');
  const isXl = useMediaQuery('(min-width: 1024px) and (max-width: 1279px)');
  const is2Xl = useMediaQuery('(min-width: 1280px) and (max-width: 1439px)');
  const is3Xl = useMediaQuery('(min-width: 1440px)');

  return { isXs, isSm, isMd, isLg, isXl, is2Xl, is3Xl };
}

export function useReducedMotion(): boolean {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}

export function useHighContrast(): boolean {
  return useMediaQuery('(prefers-contrast: more)');
}

export function useColorScheme(): 'light' | 'dark' {
  const isDark = useMediaQuery('(prefers-color-scheme: dark)');
  return isDark ? 'dark' : 'light';
}