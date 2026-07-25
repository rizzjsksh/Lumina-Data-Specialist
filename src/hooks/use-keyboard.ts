// @/hooks/use-keyboard.ts
import { useHotkeys } from 'react-hotkeys-hook';

export function useEnterKey(handler: () => void, enabled = true) {
  useHotkeys('enter', handler, { enabled, enableOnTags: [] });
}

export function useModEnterKey(handler: () => void, enabled = true) {
  useHotkeys('mod+enter', handler, { enabled, enableOnTags: [] });
}

export function useArrowNavigation(
  onUp: () => void,
  onDown: () => void,
  onLeft?: () => void,
  onRight?: () => void,
  enabled = true
) {
  useHotkeys('up', onUp, { enabled, enableOnTags: [] });
  useHotkeys('down', onDown, { enabled, enableOnTags: [] });
  if (onLeft) useHotkeys('left', onLeft, { enabled, enableOnTags: [] });
  if (onRight) useHotkeys('right', onRight, { enabled, enableOnTags: [] });
}

export function useCopyPaste(
  onCopy: () => void,
  onPaste: () => void,
  onCut?: () => void,
  enabled = true
) {
  useHotkeys('mod+c', onCopy, { enabled, enableOnTags: [] });
  useHotkeys('mod+v', onPaste, { enabled, enableOnTags: [] });
  if (onCut) useHotkeys('mod+x', onCut, { enabled, enableOnTags: [] });
}

export function useSelectAll(handler: () => void, enabled = true) {
  useHotkeys('mod+a', handler, { enabled, enableOnTags: [] });
}

export function useFind(handler: () => void, enabled = true) {
  useHotkeys('mod+f', handler, { enabled, enableOnTags: [] });
}

export function useSave(handler: () => void, enabled = true) {
  useHotkeys('mod+s', handler, { enabled, enableOnTags: [] });
}

export function useUndoRedo(
  onUndo: () => void,
  onRedo: () => void,
  enabled = true
) {
  useHotkeys('mod+z', onUndo, { enabled, enableOnTags: [] });
  useHotkeys('mod+shift+z', onRedo, { enabled, enableOnTags: [] });
  useHotkeys('mod+y', onRedo, { enabled, enableOnTags: [] });
}

export function useZoom(
  onZoomIn: () => void,
  onZoomOut: () => void,
  onResetZoom: () => void,
  enabled = true
) {
  useHotkeys('mod+=', onZoomIn, { enabled, enableOnTags: [] });
  useHotkeys('mod+-', onZoomOut, { enabled, enableOnTags: [] });
  useHotkeys('mod+0', onResetZoom, { enabled, enableOnTags: [] });
}

export function useFullscreen(handler: () => void, enabled = true) {
  useHotkeys('f', handler, { enabled, enableOnTags: [] });
}

export function useHelp(handler: () => void, enabled = true) {
  useHotkeys('?', handler, { enabled, enableOnTags: [] });
  useHotkeys('mod+/', handler, { enabled, enableOnTags: [] });
}

export function useEscapeKey(handler: () => void, enabled = true) {
  useHotkeys('esc', handler, { enabled, enableOnTags: [] });
}

export function useTabKey(handler: (shiftKey: boolean) => void, enabled = true) {
  useHotkeys('tab', (event) => handler(event.shiftKey), { enabled, enableOnTags: [] });
}