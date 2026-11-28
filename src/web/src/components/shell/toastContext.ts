// The toast of the app: a short confirmation at the bottom right, with an optional action such as "Undo".

import { createContext, useContext } from "react";

export interface ToastAction {
  label: string;
  run: () => void;
}

export type ShowToast = (text: string, action?: ToastAction) => void;

export const ToastContext = createContext<ShowToast>(() => {});

export function useToast(): ShowToast {
  return useContext(ToastContext);
}
