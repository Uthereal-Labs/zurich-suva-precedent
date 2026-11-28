// The cover page and the guided tour show once in each browser session. The flags stay in sessionStorage: they are
// viewer conveniences, not data, and they end with the session.

const COVER = "precedent.cover";
const TOUR = "precedent.tour";
const TOUR_EVENT = "precedent:tour";

function read(key: string): boolean {
  try {
    return sessionStorage.getItem(key) === "seen";
  } catch {
    return false;
  }
}

function write(key: string): void {
  try {
    sessionStorage.setItem(key, "seen");
  } catch {
    // A private window: the element shows again on the next load.
  }
}

export const coverSeen = (): boolean => read(COVER);
export const markCoverSeen = (): void => write(COVER);
export const tourSeen = (): boolean => read(TOUR);
export const markTourSeen = (): void => write(TOUR);

/** Start the tour from anywhere, for example the profile menu. */
export function startTour(): void {
  window.dispatchEvent(new Event(TOUR_EVENT));
}

export function onTourStart(start: () => void): () => void {
  window.addEventListener(TOUR_EVENT, start);
  return () => window.removeEventListener(TOUR_EVENT, start);
}
