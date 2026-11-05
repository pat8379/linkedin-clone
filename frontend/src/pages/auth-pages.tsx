import { type FormEvent, type ReactNode, useState } from "react"
import { Link, Navigate, useNavigate } from "react-router-dom"
import { toast } from "sonner"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { apiRoutes } from "@/api/routes"
import { api } from "@/lib/api"
import { useAuth } from "@/lib/auth"
import type { AuthResponse } from "@/lib/types"

function AuthCard({
  title,
  children,
  footer,
}: {
  title: string
  children: ReactNode
  footer: ReactNode
}) {
  return (
    <main className="flex min-h-svh items-center justify-center px-4 py-10">
      <Card className="w-full max-w-md">
        <CardHeader>
          <Link to="/" className="text-2xl font-semibold tracking-tight text-primary">
            Cove
          </Link>
          <CardTitle>{title}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {children}
          <p className="text-sm text-muted-foreground">{footer}</p>
        </CardContent>
      </Card>
    </main>
  )
}

export function LoginPage() {
  const { user, ready, loginWith } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [busy, setBusy] = useState(false)

  if (ready && user) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      const result = await api<AuthResponse>(apiRoutes.auth.login, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      })
      loginWith(result)
      navigate("/")
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not sign in")
    } finally {
      setBusy(false)
    }
  }

  async function useSample() {
    setBusy(true)
    try {
      const result = await api<AuthResponse>(apiRoutes.auth.demo, { method: "POST" })
      loginWith(result)
      navigate("/")
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Sample account is unavailable")
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthCard
      title="Sign in"
      footer={
        <>
          New to Cove?{" "}
          <Link to="/register" className="font-semibold text-primary">
            Join now
          </Link>
        </>
      }
    >
      <form className="space-y-3" onSubmit={onSubmit}>
        <Input
          type="email"
          required
          autoComplete="email"
          placeholder="Email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Input
          type="password"
          required
          autoComplete="current-password"
          placeholder="Password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <Button type="submit" className="w-full" disabled={busy}>
          Sign in
        </Button>
      </form>
      <Button type="button" variant="outline" className="w-full" disabled={busy} onClick={useSample}>
        Use sample account
      </Button>
    </AuthCard>
  )
}

export function RegisterPage() {
  const { user, ready, loginWith } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [busy, setBusy] = useState(false)

  if (ready && user) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      const result = await api<AuthResponse>(apiRoutes.auth.register, {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, password }),
      })
      loginWith(result)
      navigate("/")
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not create the account")
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthCard
      title="Join Cove"
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-primary">
            Sign in
          </Link>
        </>
      }
    >
      <form className="space-y-3" onSubmit={onSubmit}>
        <Input
          required
          autoComplete="name"
          placeholder="Full name"
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
        />
        <Input
          type="email"
          required
          autoComplete="email"
          placeholder="Email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Input
          type="password"
          required
          minLength={8}
          autoComplete="new-password"
          placeholder="Password (at least 8 characters)"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <Button type="submit" className="w-full" disabled={busy}>
          Create account
        </Button>
      </form>
    </AuthCard>
  )
}
