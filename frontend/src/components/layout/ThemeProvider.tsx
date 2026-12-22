"use client";

import { createContext, useContext, useEffect, useState } from "react";

type Theme = "dark" | "light";

const ThemeContext = createContext<{ theme: Theme; toggle: () => void }>({
  theme: "dark",
  toggle: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>("dark");

  useEffect(() => {
    // Reading localStorage during the initial render (e.g. via a lazy useState
    // initializer) would mismatch the server-rendered "dark" default and trigger a
    // hydration warning, so this intentionally syncs from storage only after mount.
    const stored = typeof window !== "undefined" ? (localStorage.getItem("alphadesk-theme") as Theme | null) : null;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- see comment above
    if (stored) setTheme(stored);
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("alphadesk-theme", theme);
    } catch {
      // private browsing / blocked storage -- theme just won't persist, that's fine
    }
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, toggle: () => setTheme((t) => (t === "dark" ? "light" : "dark")) }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
