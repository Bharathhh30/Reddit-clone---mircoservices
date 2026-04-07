import { useState, useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { Link, useSearchParams } from "react-router-dom"
import { Loader2 } from "lucide-react"
import { resetPasswordSchema, type ResetPasswordFormData } from "../schemas/auth.schema"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { isAxiosError } from "axios"
import api from "@/lib/axios"

export function ResetPasswordForm() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get("token")

  const [error, setError] = useState("")
  const [success, setSuccess] = useState("")
  const [validating, setValidating] = useState(true)
  const [tokenValid, setTokenValid] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordFormData>({
    resolver: zodResolver(resetPasswordSchema),
  })

  useEffect(() => {
    if (!token) {
      setError("Missing reset token")
      setValidating(false)
      return
    }

    api
      .get(`/auth/reset-password?token=${encodeURIComponent(token)}`)
      .then(() => {
        setTokenValid(true)
      })
      .catch((err) => {
        if (isAxiosError(err)) {
          const detail = err.response?.data?.detail
          setError(typeof detail === "string" ? detail : "Invalid or expired token")
        } else {
          setError("Invalid or expired token")
        }
      })
      .finally(() => setValidating(false))
  }, [token])

  async function onSubmit(data: ResetPasswordFormData) {
    if (!token) return
    setError("")
    setSuccess("")
    try {
      const { data: res } = await api.post("/auth/reset-password", {
        token,
        new_password: data.new_password,
      })
      setSuccess(res.message || "Password reset successfully!")
      setTokenValid(false)
    } catch (err) {
      if (isAxiosError(err)) {
        const detail = err.response?.data?.detail
        setError(typeof detail === "string" ? detail : "Reset failed")
      } else {
        setError("Something went wrong")
      }
    }
  }

  if (validating) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <Card className="w-full max-w-sm border-border shadow-sm">
          <CardContent className="flex items-center justify-center py-10">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <Card className="w-full max-w-sm border-border shadow-sm">
        <CardHeader className="space-y-1">
          <CardTitle className="text-xl font-semibold">Reset password</CardTitle>
          <CardDescription className="text-muted-foreground">
            {tokenValid ? "Enter your new password" : "Password reset"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {error && !success && (
            <div className="rounded-md border border-destructive/50 bg-destructive/10 px-3 py-2 text-sm text-destructive mb-4">
              {error}
            </div>
          )}

          {success && (
            <div className="space-y-4">
              <div className="rounded-md border border-green-500/50 bg-green-500/10 px-3 py-2 text-sm text-green-700 dark:text-green-400">
                {success}
              </div>
              <p className="text-center text-sm text-muted-foreground">
                <Link to="/login" className="text-foreground underline hover:text-foreground/80">
                  Back to sign in
                </Link>
              </p>
            </div>
          )}

          {tokenValid && !success && (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="new_password">New password</Label>
                <Input
                  id="new_password"
                  type="password"
                  placeholder="••••••••"
                  autoComplete="new-password"
                  {...register("new_password")}
                />
                {errors.new_password && (
                  <p className="text-xs text-destructive">{errors.new_password.message}</p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Reset password
              </Button>
            </form>
          )}

          {!tokenValid && !success && (
            <p className="text-center text-sm text-muted-foreground">
              <Link to="/forgot-password" className="text-foreground underline hover:text-foreground/80">
                Request a new reset link
              </Link>
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
