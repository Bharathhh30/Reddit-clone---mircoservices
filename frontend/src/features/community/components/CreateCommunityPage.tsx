import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import api from "@/lib/axios"

const COMMUNITY_TYPES = [
  { value: "public", label: "Public", desc: "Anyone can view, post, and comment." },
  { value: "private", label: "Private", desc: "Only approved members can view and post." },
] as const

export function CreateCommunityPage() {
  const navigate = useNavigate()
  const [title, setTitle] = useState("")
  const [description, setDescription] = useState("")
  const [rules, setRules] = useState("")
  const [communityType, setCommunityType] = useState<"public" | "private">("public")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState("")

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (title.trim().length < 3) {
      setError("Community name must be at least 3 characters")
      return
    }
    setError("")
    setIsSubmitting(true)
    try {
      const { data } = await api.post("/communities", {
        title: title.trim(),
        description: description.trim() || undefined,
        rules: rules.trim() || undefined,
        community_type: communityType,
      })
      navigate(`/r/${data.slug}`)
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setError(typeof detail === "string" ? detail : "Failed to create community")
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-foreground">Create a community</h1>
        <p className="text-xs text-muted-foreground mt-1">
          Build and grow a community about something you care about.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Name */}
        <div className="space-y-1.5">
          <Label htmlFor="title" className="text-sm font-medium">
            Name <span className="text-destructive">*</span>
          </Label>
          <Input
            id="title"
            placeholder="community name"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={50}
            className="h-9"
          />
          <p className="text-[10px] text-muted-foreground">
            This will also generate the URL slug (e.g. r/my-community).
          </p>
        </div>

        {/* Description */}
        <div className="space-y-1.5">
          <Label htmlFor="description" className="text-sm font-medium">
            Description
          </Label>
          <Textarea
            id="description"
            placeholder="What is this community about?"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={3}
            className="resize-none text-sm"
          />
        </div>

        {/* Rules */}
        <div className="space-y-1.5">
          <Label htmlFor="rules" className="text-sm font-medium">
            Rules
          </Label>
          <Textarea
            id="rules"
            placeholder="Community guidelines (optional)"
            value={rules}
            onChange={(e) => setRules(e.target.value)}
            rows={3}
            className="resize-none text-sm"
          />
        </div>

        {/* Type */}
        <div className="space-y-2">
          <Label className="text-sm font-medium">Community type</Label>
          <div className="space-y-2">
            {COMMUNITY_TYPES.map((t) => (
              <label
                key={t.value}
                className={`flex cursor-pointer items-start gap-3 rounded-md border p-3 transition-colors ${
                  communityType === t.value
                    ? "border-foreground bg-secondary/50"
                    : "border-border hover:border-muted-foreground/30"
                }`}
              >
                <input
                  type="radio"
                  name="community_type"
                  value={t.value}
                  checked={communityType === t.value}
                  onChange={() => setCommunityType(t.value)}
                  className="mt-0.5 accent-foreground"
                />
                <div>
                  <p className="text-sm font-medium text-foreground">{t.label}</p>
                  <p className="text-xs text-muted-foreground">{t.desc}</p>
                </div>
              </label>
            ))}
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-sm text-destructive">{error}</p>
        )}

        {/* Submit */}
        <div className="flex gap-3">
          <Button
            type="button"
            variant="outline"
            className="h-9"
            onClick={() => navigate(-1)}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            className="h-9"
            disabled={isSubmitting || title.trim().length < 3}
          >
            {isSubmitting ? "Creating…" : "Create Community"}
          </Button>
        </div>
      </form>
    </div>
  )
}
