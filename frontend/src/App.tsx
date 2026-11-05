import { Navigate, Route, Routes } from "react-router-dom"
import { Shell } from "@/components/shell"
import { LoadingCards } from "@/components/states"
import { useAuth } from "@/lib/auth"
import { LoginPage, RegisterPage } from "@/pages/auth-pages"
import { HomePage } from "@/pages/home"
import { NetworkPage } from "@/pages/network"
import { ProfilePage } from "@/pages/profile"
import { SearchPage } from "@/pages/search"

function RequireAuth() {
  const { user, ready } = useAuth()
  if (!ready) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <LoadingCards />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return <Shell />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/in/:id" element={<ProfilePage />} />
        <Route path="/network" element={<NetworkPage />} />
        <Route path="/search" element={<SearchPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
