/** Device preferences only. Nothing here is workspace data. */
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Theme = "light" | "dark";
export type Motion = "system" | "reduce" | "allow";

const THEME_KEY = "aegis.theme";
const MOTION_KEY = "aegis.motion";

const read = (key: string) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};
const write = (key: string, value: string | null) => {
  try {
    value === null ? localStorage.removeItem(key) : localStorage.setItem(key, value);
  } catch {
    /* storage may be blocked */
  }
};

const media = (query: string) => (typeof window !== "undefined" && window.matchMedia ? window.matchMedia(query) : null);

function useMedia(query: string) {
  const [matches, setMatches] = useState(() => !!media(query)?.matches);
  useEffect(() => {
    const list = media(query);
    if (!list?.addEventListener) return;
    const update = () => setMatches(list.matches);
    list.addEventListener("change", update);
    return () => list.removeEventListener("change", update);
  }, [query]);
  return matches;
}

interface Preferences {
  theme: Theme;
  toggleTheme: () => void;
  setTheme: (theme: Theme | "system") => void;
  themeChoice: Theme | "system";
  motion: Motion;
  setMotion: (motion: Motion) => void;
  reducedMotion: boolean;
}

const Context = createContext<Preferences | null>(null);

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const systemDark = useMedia("(prefers-color-scheme: dark)");
  const systemReduce = useMedia("(prefers-reduced-motion: reduce)");
  const [themeChoice, setChoice] = useState<Theme | "system">(() => {
    const stored = read(THEME_KEY);
    return stored === "light" || stored === "dark" ? stored : "system";
  });
  const [motion, setMotionState] = useState<Motion>(() => {
    const stored = read(MOTION_KEY);
    return stored === "reduce" || stored === "allow" ? stored : "system";
  });
  const theme: Theme = themeChoice === "system" ? (systemDark ? "dark" : "light") : themeChoice;
  const reducedMotion = motion === "system" ? systemReduce : motion === "reduce";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#0C0E11" : "#FAF6F0");
  }, [theme]);
  useEffect(() => {
    document.documentElement.dataset.motion = reducedMotion ? "reduce" : "allow";
  }, [reducedMotion]);

  const setTheme = (next: Theme | "system") => {
    setChoice(next);
    write(THEME_KEY, next === "system" ? null : next);
  };

  return (
    <Context.Provider
      value={{
        theme,
        themeChoice,
        setTheme,
        toggleTheme: () => setTheme(theme === "dark" ? "light" : "dark"),
        motion,
        setMotion: (next) => {
          setMotionState(next);
          write(MOTION_KEY, next === "system" ? null : next);
        },
        reducedMotion,
      }}
    >
      {children}
    </Context.Provider>
  );
}

export function usePreferences() {
  const value = useContext(Context);
  if (!value) throw new Error("PreferencesProvider missing");
  return value;
}
