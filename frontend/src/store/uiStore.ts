import { create } from "zustand"

type Theme = "light" | "dark" | "system"

type UIState = {
  theme: Theme
  sidebarOpen: boolean
  viewingPostId: string | null
  toastMessage: string | null
  toastPostId: string | null
  setTheme: (theme: Theme) => void
  toggleSidebar: () => void
  setViewingPostId: (id: string | null) => void
  showToast: (message: string, postId?: string) => void
  clearToast: () => void
}

function getInitialTheme(): Theme {
  return (localStorage.getItem("theme") as Theme) || "dark"
}

function applyTheme(theme: Theme) {
  const root = document.documentElement
  if (theme === "system") {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches
    root.classList.toggle("dark", prefersDark)
  } else {
    root.classList.toggle("dark", theme === "dark")
  }
}

const initialTheme = getInitialTheme()
applyTheme(initialTheme)

export const useUIStore = create<UIState>((set) => ({
  theme: initialTheme,
  sidebarOpen: true,
  viewingPostId: null,
  toastMessage: null,
  toastPostId: null,

  setTheme: (theme) => {
    localStorage.setItem("theme", theme)
    applyTheme(theme)
    set({ theme })
  },

  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),

  setViewingPostId: (id) => set({ viewingPostId: id }),

  showToast: (message, postId) => {
    set({ toastMessage: message, toastPostId: postId ?? null })
    setTimeout(() => {
      set((s) => (s.toastMessage === message ? { toastMessage: null, toastPostId: null } : s))
    }, 5000)
  },

  clearToast: () => set({ toastMessage: null, toastPostId: null }),
}))
