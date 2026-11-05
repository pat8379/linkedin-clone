export type User = {
  id: string
  email: string
  full_name: string
  headline: string
  about: string
  location: string
}

export type AuthResponse = {
  token: string
  user: User
}

export type ConnectionState = {
  id: string
  status: "pending" | "accepted" | "declined"
  direction: "incoming" | "outgoing"
}

export type PersonBrief = {
  id: string
  full_name: string
  headline: string
}

export type PersonCard = PersonBrief & {
  location: string
  connection: ConnectionState | null
}

export type Experience = {
  id: string
  title: string
  company: string
  start_date: string
  end_date: string | null
  description: string
  position: number
}

export type Education = {
  id: string
  school: string
  degree: string
  field_of_study: string
  start_year: number | null
  end_year: number | null
  position: number
}

export type Skill = {
  id: string
  name: string
}

export type Profile = {
  id: string
  full_name: string
  headline: string
  about: string
  location: string
  connection_count: number
  connection: ConnectionState | null
  experiences: Experience[]
  educations: Education[]
  skills: Skill[]
}

export type Post = {
  id: string
  body: string
  created_at: string
  author: PersonBrief
  like_count: number
  liked_by_me: boolean
  comment_count: number
}

export type Comment = {
  id: string
  body: string
  created_at: string
  author: PersonBrief
}

export type ConnectionPeer = {
  id: string
  status: "pending" | "accepted" | "declined"
  created_at: string
  user: PersonBrief
}
