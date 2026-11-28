// A virtualised list that the React Compiler can memoize. TanStack's own React hook changes one object during the
// render; here the virtualizer takes its options in a layout effect, and the render reads an immutable snapshot.

import { elementScroll, observeElementOffset, observeElementRect, Virtualizer, type VirtualItem } from "@tanstack/virtual-core";
import { useLayoutEffect, useState, type Key } from "react";

interface VirtualListOptions {
  count: number;
  getScrollElement: () => HTMLElement | null;
  estimateSize: (index: number) => number;
  getItemKey?: (index: number) => Key;
  measureElement?: (element: Element) => number;
  overscan?: number;
}

interface Snapshot {
  items: VirtualItem[];
  totalSize: number;
  /** Changes only when an item or the size changes, so an equal snapshot does not render again. */
  signature: string;
}

const EMPTY: Snapshot = { items: [], totalSize: 0, signature: "" };

function snapshotOf(virtualizer: Virtualizer<HTMLElement, Element>): Snapshot {
  const items = virtualizer.getVirtualItems();
  const totalSize = virtualizer.getTotalSize();
  const signature = `${totalSize}|${items.map((item) => `${String(item.key)}:${item.start}:${item.size}`).join(",")}`;
  return { items, totalSize, signature };
}

/** The visible items, the total height, and the virtualizer for scrolling and measuring (in effects and handlers). */
export function useVirtualList(options: VirtualListOptions) {
  const { count, getScrollElement, estimateSize, getItemKey, measureElement, overscan } = options;
  const [snapshot, setSnapshot] = useState(EMPTY);
  const [virtualizer] = useState(() => new Virtualizer<HTMLElement, Element>(resolve(options, setSnapshot)));

  useLayoutEffect(() => virtualizer._didMount(), [virtualizer]);
  useLayoutEffect(() => {
    virtualizer.setOptions(resolve({ count, getScrollElement, estimateSize, getItemKey, measureElement, overscan }, setSnapshot));
    const cleanup = virtualizer._willUpdate();
    update(virtualizer, setSnapshot);
    return cleanup;
  }, [virtualizer, count, getScrollElement, estimateSize, getItemKey, measureElement, overscan]);

  return { items: snapshot.items, totalSize: snapshot.totalSize, virtualizer };
}

function update(virtualizer: Virtualizer<HTMLElement, Element>, setSnapshot: (change: (snapshot: Snapshot) => Snapshot) => void) {
  const next = snapshotOf(virtualizer);
  setSnapshot((current) => (current.signature === next.signature ? current : next));
}

function resolve(options: VirtualListOptions, setSnapshot: (change: (snapshot: Snapshot) => Snapshot) => void) {
  return {
    observeElementRect,
    observeElementOffset,
    scrollToFn: elementScroll,
    ...options,
    onChange: (instance: Virtualizer<HTMLElement, Element>) => update(instance, setSnapshot),
  };
}
