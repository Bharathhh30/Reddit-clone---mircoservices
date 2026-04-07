import { useEffect } from "react"
import { Outlet, useLocation } from "react-router-dom"
import { Navbar } from "@/components/shared/Navbar"
import { Sidebar } from "@/components/shared/Sidebar"
import { useAuthStore } from "@/store/authStore"
import { useNotificationStore } from "@/store/notificationStore"
import { TooltipProvider } from "@/components/ui/tooltip"

const AUTH_PAGES = new Set(["/login", "/register", "/forgot-password", "/reset-password"])
const NO_SIDEBAR_PREFIXES = ["/u/", "/search"]

export function RootLayout() {
  const { isAuthenticated, fetchMe } = useAuthStore()
  const fetchUnreadCount = useNotificationStore((s) => s.fetchUnreadCount)
  const location = useLocation()
  const isAuthPage = AUTH_PAGES.has(location.pathname)
  const hideSidebar = NO_SIDEBAR_PREFIXES.some((p) => location.pathname.startsWith(p))

  useEffect(() => {
    if (isAuthenticated) {
      fetchMe()
      fetchUnreadCount()
    }
  }, [isAuthenticated, fetchMe, fetchUnreadCount])

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-background text-foreground">
        {!isAuthPage && <Navbar />}

        {isAuthPage ? (
          <Outlet />
        ) : (
          <div className="mx-auto max-w-5xl px-4 py-4">
            <div className="flex gap-6">
              {/* Main content */}
              <main className="min-w-0 flex-1">
                <Outlet />
              </main>

              {/* Sidebar — hidden on mobile and profile pages */}
              {!hideSidebar && (
                <div className="hidden lg:block">
                  <div className="sticky top-16">
                    <Sidebar />
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </TooltipProvider>
  )
}
