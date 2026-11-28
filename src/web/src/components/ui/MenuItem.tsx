// One choice of a menu.

import { Menu } from "@base-ui/react/menu";
import type { ReactNode } from "react";

interface MenuItemProps {
  onClick: () => void;
  /** The language of the label, when it differs from the interface. */
  lang?: string;
  /** A mark at the right end, such as the check of the current choice. */
  end?: ReactNode;
  children: ReactNode;
}

export function MenuItem({ onClick, lang, end, children }: MenuItemProps) {
  return (
    <Menu.Item
      lang={lang}
      className={`${end === undefined ? "" : "flex items-center justify-between gap-4"} cursor-pointer rounded-lg px-2.5 py-2 text-[13.5px] text-ink outline-none data-[highlighted]:bg-panel`}
      onClick={onClick}
    >
      {children}
      {end}
    </Menu.Item>
  );
}
