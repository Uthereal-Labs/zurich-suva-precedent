// State that belongs to one key, such as the open ruling. It starts again from its initial value when the key
// changes, without an effect: React adjusts the state during the render (react.dev, "You might not need an effect").

import { useState } from "react";

export function useKeyedState<T>(key: string, initial: T): [T, (value: T) => void] {
  const [state, setState] = useState({ key, value: initial });
  const set = (value: T) => setState({ key, value });
  if (state.key !== key) {
    setState({ key, value: initial });
    return [initial, set];
  }
  return [state.value, set];
}
