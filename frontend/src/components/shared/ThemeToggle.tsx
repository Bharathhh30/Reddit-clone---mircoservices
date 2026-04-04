import { Moon, Sun, Monitor } from "lucide-react"
import { useUIStore } from "@/store/uiStore"

export function ThemeToggle() {
  const { theme, setTheme } = useUIStore()

  function cycle() {
    const next = theme === "dark" ? "light" : theme === "light" ? "system" : "dark"
    setTheme(next)
  }

  return (
    <button
      onClick={cycle}
      className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-accent-foreground transition-colors"
      aria-label="Toggle theme"
    >
      {theme === "dark" && <Moon className="h-4 w-4" />}
      {theme === "light" && <Sun className="h-4 w-4" />}
      {theme === "system" && <Monitor className="h-4 w-4" />}
    </button>
  )
}
