import { type FormEvent, type ReactNode, useCallback, useEffect, useState } from "react"
import { useParams } from "react-router-dom"
import { toast } from "sonner"
import { ConnectActions } from "@/components/connect-actions"
import { PersonAvatar } from "@/components/person-avatar"
import { ErrorState, LoadingCards } from "@/components/states"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { api } from "@/lib/api"
import { useAuth } from "@/lib/auth"
import { connectionLabel, formatMonthYear } from "@/lib/format"
import type { Education, Experience, Profile } from "@/lib/types"

export function ProfilePage() {
  const { id } = useParams()
  const { user, refresh } = useAuth()
  const [profile, setProfile] = useState<Profile | null>(null)
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading")
  const [message, setMessage] = useState("")

  const load = useCallback(async () => {
    if (!id) return
    setStatus("loading")
    try {
      setProfile(await api<Profile>(`/api/users/${id}`))
      setStatus("ready")
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not load this profile")
      setStatus("error")
    }
  }, [id])

  useEffect(() => {
    void load()
  }, [load])

  if (status === "loading") {
    return (
      <div className="mx-auto max-w-3xl px-4 py-4">
        <LoadingCards count={2} />
      </div>
    )
  }
  if (status === "error" || !profile || !user) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-4">
        <ErrorState message={message || "Could not load this profile"} onRetry={() => void load()} />
      </div>
    )
  }

  const own = profile.id === user.id

  return (
    <div className="mx-auto max-w-3xl space-y-4 px-4 py-4">
      <Card>
        <div className="h-28 bg-primary md:h-40" />
        <CardContent className="-mt-12 space-y-3">
          <PersonAvatar name={profile.full_name} className="size-24 border-4 border-card text-2xl" />
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="text-2xl font-semibold">{profile.full_name}</h1>
              <p>{profile.headline || "No headline yet"}</p>
              <p className="text-sm text-muted-foreground">
                {[profile.location, connectionLabel(profile.connection_count)].filter(Boolean).join(" · ")}
              </p>
            </div>
            {own ? (
              <IntroEditor profile={profile} onSaved={() => void Promise.all([load(), refresh()])} />
            ) : (
              <ConnectActions userId={profile.id} connection={profile.connection} onChange={() => void load()} />
            )}
          </div>
          {profile.about && <p className="whitespace-pre-wrap text-sm leading-6">{profile.about}</p>}
        </CardContent>
      </Card>

      <Section
        title="Experience"
        action={own ? <ExperienceEditor profile={profile} onSaved={() => void load()} /> : null}
      >
        {profile.experiences.length === 0 ? (
          <p className="text-sm text-muted-foreground">No experience yet.</p>
        ) : (
          <ul className="space-y-4">
            {profile.experiences.map((item) => (
              <li key={item.id} className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-semibold">{item.title}</p>
                  <p className="text-sm">{item.company}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatMonthYear(item.start_date)} – {item.end_date ? formatMonthYear(item.end_date) : "Present"}
                  </p>
                  {item.description && <p className="mt-1 text-sm whitespace-pre-wrap">{item.description}</p>}
                </div>
                {own && <ExperienceEditor profile={profile} experience={item} onSaved={() => void load()} />}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section
        title="Education"
        action={own ? <EducationEditor profile={profile} onSaved={() => void load()} /> : null}
      >
        {profile.educations.length === 0 ? (
          <p className="text-sm text-muted-foreground">No education yet.</p>
        ) : (
          <ul className="space-y-4">
            {profile.educations.map((item) => (
              <li key={item.id} className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-semibold">{item.school}</p>
                  <p className="text-sm">{[item.degree, item.field_of_study].filter(Boolean).join(", ")}</p>
                  <p className="text-xs text-muted-foreground">
                    {item.start_year ?? ""}
                    {item.start_year || item.end_year ? " – " : ""}
                    {item.end_year ?? (item.start_year ? "Present" : "")}
                  </p>
                </div>
                {own && <EducationEditor profile={profile} education={item} onSaved={() => void load()} />}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title="Skills" action={own ? <SkillAdder onSaved={() => void load()} /> : null}>
        {profile.skills.length === 0 ? (
          <p className="text-sm text-muted-foreground">No skills yet.</p>
        ) : (
          <ul className="flex flex-wrap gap-2">
            {profile.skills.map((skill) => (
              <li key={skill.id}>
                <Badge variant="secondary" className="h-7 gap-1 px-2">
                  {skill.name}
                  {own && (
                    <button
                      type="button"
                      aria-label={`Remove ${skill.name}`}
                      className="text-muted-foreground hover:text-foreground"
                      onClick={() => void removeSkill(skill.id, load)}
                    >
                      ×
                    </button>
                  )}
                </Badge>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}

function Section({
  title,
  action,
  children,
}: {
  title: string
  action?: ReactNode
  children: ReactNode
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {action && <CardAction>{action}</CardAction>}
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

async function removeSkill(id: string, reload: () => Promise<void>) {
  try {
    await api(`/api/users/me/skills/${id}`, { method: "DELETE" })
    await reload()
  } catch (error) {
    toast.error(error instanceof Error ? error.message : "Could not remove the skill")
  }
}

function IntroEditor({ profile, onSaved }: { profile: Profile; onSaved: () => void }) {
  const [open, setOpen] = useState(false)
  const [fullName, setFullName] = useState(profile.full_name)
  const [headline, setHeadline] = useState(profile.headline)
  const [location, setLocation] = useState(profile.location)
  const [about, setAbout] = useState(profile.about)
  const [busy, setBusy] = useState(false)

  function onOpenChange(next: boolean) {
    if (next) {
      setFullName(profile.full_name)
      setHeadline(profile.headline)
      setLocation(profile.location)
      setAbout(profile.about)
    }
    setOpen(next)
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      await api("/api/users/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, headline, location, about }),
      })
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save your profile")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <Button type="button" onClick={() => onOpenChange(true)}>
        Edit intro
      </Button>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Edit intro</DialogTitle>
        </DialogHeader>
        <form className="space-y-3" onSubmit={onSubmit}>
          <Input value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="Name" required />
          <Input value={headline} onChange={(event) => setHeadline(event.target.value)} placeholder="Headline" />
          <Input value={location} onChange={(event) => setLocation(event.target.value)} placeholder="Location" />
          <Textarea value={about} onChange={(event) => setAbout(event.target.value)} placeholder="About" rows={5} />
          <DialogFooter>
            <Button type="submit" disabled={busy}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function ExperienceEditor({
  experience,
  onSaved,
}: {
  profile: Profile
  experience?: Experience
  onSaved: () => void
}) {
  const [open, setOpen] = useState(false)
  const [title, setTitle] = useState(experience?.title ?? "")
  const [company, setCompany] = useState(experience?.company ?? "")
  const [startDate, setStartDate] = useState(experience?.start_date ?? "")
  const [endDate, setEndDate] = useState(experience?.end_date ?? "")
  const [current, setCurrent] = useState(experience ? experience.end_date === null : true)
  const [description, setDescription] = useState(experience?.description ?? "")
  const [busy, setBusy] = useState(false)

  function onOpenChange(next: boolean) {
    if (next) {
      setTitle(experience?.title ?? "")
      setCompany(experience?.company ?? "")
      setStartDate(experience?.start_date ?? "")
      setEndDate(experience?.end_date ?? "")
      setCurrent(experience ? experience.end_date === null : true)
      setDescription(experience?.description ?? "")
    }
    setOpen(next)
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    const payload = {
      title,
      company,
      start_date: startDate,
      end_date: current ? null : endDate || null,
      description,
      clear_end_date: current,
    }
    try {
      if (experience) {
        await api(`/api/users/me/experiences/${experience.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        })
      } else {
        await api("/api/users/me/experiences", { method: "POST", body: JSON.stringify(payload) })
      }
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save experience")
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!experience) return
    setBusy(true)
    try {
      await api(`/api/users/me/experiences/${experience.id}`, { method: "DELETE" })
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not remove experience")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <Button type="button" variant={experience ? "outline" : "default"} size="sm" onClick={() => onOpenChange(true)}>
        {experience ? "Edit" : "Add"}
      </Button>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{experience ? "Edit experience" : "Add experience"}</DialogTitle>
        </DialogHeader>
        <form className="space-y-3" onSubmit={onSubmit}>
          <Input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Title" required />
          <Input value={company} onChange={(event) => setCompany(event.target.value)} placeholder="Company" required />
          <label className="block text-xs text-muted-foreground">
            Start
            <Input type="date" required value={startDate} onChange={(event) => setStartDate(event.target.value)} />
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={current} onChange={(event) => setCurrent(event.target.checked)} />
            I currently work here
          </label>
          {!current && (
            <label className="block text-xs text-muted-foreground">
              End
              <Input type="date" required value={endDate} onChange={(event) => setEndDate(event.target.value)} />
            </label>
          )}
          <Textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="Description"
            rows={3}
          />
          <DialogFooter className="sm:justify-between">
            {experience ? (
              <Button type="button" variant="destructive" disabled={busy} onClick={() => void remove()}>
                Remove
              </Button>
            ) : (
              <span />
            )}
            <Button type="submit" disabled={busy}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function EducationEditor({
  education,
  onSaved,
}: {
  profile: Profile
  education?: Education
  onSaved: () => void
}) {
  const [open, setOpen] = useState(false)
  const [school, setSchool] = useState(education?.school ?? "")
  const [degree, setDegree] = useState(education?.degree ?? "")
  const [field, setField] = useState(education?.field_of_study ?? "")
  const [startYear, setStartYear] = useState(education?.start_year?.toString() ?? "")
  const [endYear, setEndYear] = useState(education?.end_year?.toString() ?? "")
  const [busy, setBusy] = useState(false)

  function onOpenChange(next: boolean) {
    if (next) {
      setSchool(education?.school ?? "")
      setDegree(education?.degree ?? "")
      setField(education?.field_of_study ?? "")
      setStartYear(education?.start_year?.toString() ?? "")
      setEndYear(education?.end_year?.toString() ?? "")
    }
    setOpen(next)
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    const payload = {
      school,
      degree,
      field_of_study: field,
      start_year: startYear ? Number(startYear) : null,
      end_year: endYear ? Number(endYear) : null,
      clear_end_year: !endYear,
    }
    try {
      if (education) {
        await api(`/api/users/me/educations/${education.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        })
      } else {
        await api("/api/users/me/educations", { method: "POST", body: JSON.stringify(payload) })
      }
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save education")
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!education) return
    setBusy(true)
    try {
      await api(`/api/users/me/educations/${education.id}`, { method: "DELETE" })
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not remove education")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <Button type="button" variant={education ? "outline" : "default"} size="sm" onClick={() => onOpenChange(true)}>
        {education ? "Edit" : "Add"}
      </Button>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{education ? "Edit education" : "Add education"}</DialogTitle>
        </DialogHeader>
        <form className="space-y-3" onSubmit={onSubmit}>
          <Input value={school} onChange={(event) => setSchool(event.target.value)} placeholder="School" required />
          <Input value={degree} onChange={(event) => setDegree(event.target.value)} placeholder="Degree" />
          <Input value={field} onChange={(event) => setField(event.target.value)} placeholder="Field of study" />
          <div className="grid grid-cols-2 gap-2">
            <Input
              inputMode="numeric"
              value={startYear}
              onChange={(event) => setStartYear(event.target.value)}
              placeholder="Start year"
            />
            <Input
              inputMode="numeric"
              value={endYear}
              onChange={(event) => setEndYear(event.target.value)}
              placeholder="End year"
            />
          </div>
          <DialogFooter className="sm:justify-between">
            {education ? (
              <Button type="button" variant="destructive" disabled={busy} onClick={() => void remove()}>
                Remove
              </Button>
            ) : (
              <span />
            )}
            <Button type="submit" disabled={busy}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function SkillAdder({ onSaved }: { onSaved: () => void }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [busy, setBusy] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      await api("/api/users/me/skills", { method: "POST", body: JSON.stringify({ name }) })
      setName("")
      setOpen(false)
      onSaved()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not add the skill")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <Button type="button" size="sm" onClick={() => setOpen(true)}>
        Add
      </Button>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add a skill</DialogTitle>
        </DialogHeader>
        <form className="space-y-3" onSubmit={onSubmit}>
          <Input value={name} onChange={(event) => setName(event.target.value)} placeholder="Skill" required />
          <DialogFooter>
            <Button type="submit" disabled={busy || !name.trim()}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
