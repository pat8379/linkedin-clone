import { type FormEvent, type ReactNode, useEffect, useState } from "react"
import { Home, Users } from "lucide-react"
import { Link, NavLink, Outlet, useNavigate, useSearchParams } from "react-router-dom"
import { PersonAvatar } from "@/components/person-avatar"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { useAuth } from "@/lib/auth"
import { cn } from "@/lib/utils"

function SearchBox() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [query, setQuery] = useState(params.get("q") ?? "")

  useEffect(() => {
    setQuery(params.get("q") ?? "")
  }, [params])

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    const next = query.trim()
    navigate(next ? `/search?q=${encodeURIComponent(next)}` : "/search")
  }

  return (
    <form onSubmit={onSubmit} className="min-w-0 flex-1">
      <Input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Search people"
        aria-label="Search people"
        className="h-9 bg-background"
      />
    </form>
  )
}

function NavItem({ to, label, icon }: { to: string; label: string; icon: ReactNode }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) =>
        cn(
          "flex flex-col items-center gap-0.5 px-2 py-2 text-xs text-muted-foreground",
          isActive && "font-semibold text-primary",
        )
      }
    >
      {icon}
      {label}
    </NavLink>
  )
}

export function Shell() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  if (!user) return null

  return (
    <div className="min-h-svh pb-16 md:pb-0">
      <header className="sticky top-0 z-40 border-b bg-card">
        <div className="mx-auto flex h-14 max-w-[1128px] items-center gap-3 px-4">
          <Link to="/" className="shrink-0 text-xl font-semibold tracking-tight text-primary">
            Cove
          </Link>
          <SearchBox />
          <nav className="hidden items-center gap-1 md:flex">
            <Button variant="ghost" onClick={() => navigate("/")}>
              Home
            </Button>
            <Button variant="ghost" onClick={() => navigate("/network")}>
              Network
            </Button>
          </nav>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Account menu">
                <PersonAvatar name={user.full_name} className="size-7" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => navigate(`/in/${user.id}`)}>View profile</DropdownMenuItem>
              <DropdownMenuItem
                onClick={() => {
                  logout()
                  navigate("/login")
                }}
              >
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>
      <Outlet />
      <nav className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-3 border-t bg-card md:hidden">
        <NavItem to="/" label="Home" icon={<Home className="size-5" />} />
        <NavItem to="/network" label="Network" icon={<Users className="size-5" />} />
        <NavItem to={`/in/${user.id}`} label="Me" icon={<PersonAvatar name={user.full_name} className="size-5" />} />
      </nav>
    </div>
  )
}
