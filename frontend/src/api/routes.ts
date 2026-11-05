const root = "/api"

function withQuery(path: string, params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, String(value))
  }
  const query = search.toString()
  return query ? `${path}?${query}` : path
}

export const apiRoutes = {
  auth: {
    login: `${root}/auth/login`,
    register: `${root}/auth/register`,
    demo: `${root}/auth/demo`,
    me: `${root}/auth/me`,
  },
  user: (id: string) => `${root}/users/${id}`,
  me: `${root}/users/me`,
  experiences: `${root}/users/me/experiences`,
  experience: (id: string) => `${root}/users/me/experiences/${id}`,
  educations: `${root}/users/me/educations`,
  education: (id: string) => `${root}/users/me/educations/${id}`,
  skills: `${root}/users/me/skills`,
  skill: (id: string) => `${root}/users/me/skills/${id}`,
  feed: (limit: number, offset?: number) => withQuery(`${root}/feed`, { limit, offset }),
  posts: `${root}/posts`,
  post: (id: string) => `${root}/posts/${id}`,
  postLike: (id: string) => `${root}/posts/${id}/like`,
  postComments: (id: string) => `${root}/posts/${id}/comments`,
  comment: (id: string) => `${root}/comments/${id}`,
  connections: `${root}/connections`,
  connectionsByStatus: (status: "pending" | "accepted") => withQuery(`${root}/connections`, { status }),
  connection: (id: string) => `${root}/connections/${id}`,
  acceptConnection: (id: string) => `${root}/connections/${id}/accept`,
  declineConnection: (id: string) => `${root}/connections/${id}/decline`,
  searchPeople: (query: string) => withQuery(`${root}/search/people`, { q: query }),
  suggestions: (limit: number) => withQuery(`${root}/people/suggestions`, { limit }),
} as const
