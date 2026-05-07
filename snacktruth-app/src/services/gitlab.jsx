import axios from 'axios'


const base = import.meta.env.VITE_GITLAB_BASE
const projectRef = import.meta.env.VITE_GITLAB_PROJECT_ID

// const token = import.meta.env.VITE_GITLAB_TOKEN
const BASE = `${base}/projects/${encodeURIComponent(projectRef)}`

// const authHeaders = token ? { 'PRIVATE-TOKEN': token } : undefined

// export async function getProject() {
//   try {
//     const res = await axios.get(BASE, { headers: authHeaders })
//     return res.data
//   } catch (err) {
//     console.error('GitLab getProject error:', err)
//     return null
//   }
// }

export async function getContributors() {
  try {
    const res = await axios.get(`${BASE}/repository/contributors`, {
      // headers: authHeaders,
    })
    return res.data
  } catch (err) {
    console.error('GitLab getContributors error:', err)
    return []
  }
}

export async function getCommits(params = {}) {
  try {
    const res = await axios.get(`${BASE}/repository/commits`, {
      // headers: authHeaders,
      params,
    })
    return res.data
  } catch (err) {
    console.error('GitLab getCommits error:', err)
    return []
  }
}

export async function getIssues(params = {}) {
  try {
    const res = await axios.get(`${BASE}/issues`, {
      // headers: authHeaders,
      params,
    })
    return res.data
  } catch (err) {
    console.error('GitLab getIssues error:', err)
    return []
  }
}

// export async function getMembers(params = {}) {
//   try {
//     const res = await axios.get(`${BASE}/members`, {
//       headers: authHeaders,
//       params,
//     })
//     return res.data
//   } catch (err) {
//     console.error('GitLab getMembers error:', err)
//     return []
//   }
// }


