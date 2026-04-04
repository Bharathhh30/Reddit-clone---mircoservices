import { useState, useRef } from "react"
import { useNavigate } from "react-router-dom"
import { Camera, Loader2, Save, ArrowLeft } from "lucide-react"
import { useAuthStore } from "@/store/authStore"
import { uploadToCloudinary } from "@/lib/cloudinary"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

export function SettingsPage() {
  const navigate = useNavigate()
  const { user, updateProfile } = useAuthStore()

  const [name, setName] = useState(user?.name ?? "")
  const [about, setAbout] = useState(user?.about ?? "")
  const [avatarPreview, setAvatarPreview] = useState<string | null>(user?.avatar_url ?? null)
  const [isUploading, setIsUploading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState("")
  const [success, setSuccess] = useState("")

  const fileRef = useRef<HTMLInputElement>(null)
  const pendingAvatarUrl = useRef<string | null>(null)

  async function handleAvatarChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return

    if (!file.type.startsWith("image/")) {
      setError("Please select an image file")
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Image must be under 5 MB")
      return
    }

    setError("")
    setIsUploading(true)

    // Show local preview immediately
    const localPreview = URL.createObjectURL(file)
    setAvatarPreview(localPreview)

    try {
      const url = await uploadToCloudinary(file)
      pendingAvatarUrl.current = url
      setAvatarPreview(url)
    } catch {
      setError("Failed to upload image. Check your Cloudinary config.")
      setAvatarPreview(user?.avatar_url ?? null)
      pendingAvatarUrl.current = null
    } finally {
      setIsUploading(false)
      URL.revokeObjectURL(localPreview)
    }
  }

  async function handleSave() {
    setError("")
    setSuccess("")
    setIsSaving(true)

    try {
      const payload: { name?: string; about?: string; avatar_url?: string } = {}

      if (name !== (user?.name ?? "")) payload.name = name
      if (about !== (user?.about ?? "")) payload.about = about
      if (pendingAvatarUrl.current) payload.avatar_url = pendingAvatarUrl.current

      if (Object.keys(payload).length === 0) {
        setSuccess("No changes to save")
        setIsSaving(false)
        return
      }

      await updateProfile(payload)
      pendingAvatarUrl.current = null
      setSuccess("Profile updated!")
    } catch {
      setError("Failed to save profile")
    } finally {
      setIsSaving(false)
    }
  }

  if (!user) {
    navigate("/login")
    return null
  }

  return (
    <div className="mx-auto max-w-lg space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => navigate(-1)}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <h1 className="text-lg font-semibold text-foreground">Edit Profile</h1>
      </div>

      {/* Avatar section */}
      <div className="flex flex-col items-center gap-3 rounded-md border border-border bg-card p-6">
        <div className="relative">
          {avatarPreview ? (
            <img
              src={avatarPreview}
              alt="Avatar"
              className="h-24 w-24 rounded-full object-cover border-2 border-border"
            />
          ) : (
            <div className="flex h-24 w-24 items-center justify-center rounded-full bg-primary text-primary-foreground text-3xl font-bold select-none border-2 border-border">
              {user.username[0].toUpperCase()}
            </div>
          )}

          {/* Overlay button */}
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            disabled={isUploading}
            className="absolute inset-0 flex items-center justify-center rounded-full bg-black/40 opacity-0 hover:opacity-100 transition-opacity cursor-pointer"
          >
            {isUploading ? (
              <Loader2 className="h-6 w-6 animate-spin text-white" />
            ) : (
              <Camera className="h-6 w-6 text-white" />
            )}
          </button>

          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            onChange={handleAvatarChange}
            className="hidden"
          />
        </div>

        <p className="text-xs text-muted-foreground">Click to change avatar</p>
      </div>

      {/* Form */}
      <div className="space-y-4 rounded-md border border-border bg-card p-6">
        <div className="space-y-1.5">
          <label className="text-sm font-medium text-foreground">Username</label>
          <Input value={user.username} disabled className="bg-muted cursor-not-allowed" />
          <p className="text-xs text-muted-foreground">Username cannot be changed</p>
        </div>

        <div className="space-y-1.5">
          <label className="text-sm font-medium text-foreground">Display Name</label>
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Your display name"
            maxLength={50}
          />
        </div>

        <div className="space-y-1.5">
          <label className="text-sm font-medium text-foreground">About</label>
          <textarea
            value={about}
            onChange={(e) => setAbout(e.target.value)}
            placeholder="Tell us about yourself"
            maxLength={500}
            rows={4}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring resize-none"
          />
          <p className="text-xs text-muted-foreground text-right">{about.length}/500</p>
        </div>
      </div>

      {/* Messages */}
      {error && (
        <p className="text-sm text-destructive text-center">{error}</p>
      )}
      {success && (
        <p className="text-sm text-green-600 dark:text-green-400 text-center">{success}</p>
      )}

      {/* Save */}
      <Button onClick={handleSave} disabled={isSaving || isUploading} className="w-full">
        {isSaving ? (
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        ) : (
          <Save className="mr-2 h-4 w-4" />
        )}
        Save Changes
      </Button>
    </div>
  )
}
