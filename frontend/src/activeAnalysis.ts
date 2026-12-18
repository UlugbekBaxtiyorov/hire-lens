import type { UploadedResume } from './api.ts'

const KEY = 'hirelens-active-analysis'
const LIFETIME_MS = 60 * 60 * 1000

export type ActiveAnalysis = {
  resume: UploadedResume
  jobDescription: string
  jobId: string | null
  expiresAt: number
}

/** Tab-scoped recovery metadata only; scores and resume text stay on the server. */
export function readActiveAnalysis(): ActiveAnalysis | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(KEY) ?? 'null')
    if (value && typeof value.resume?.id === 'string' &&
      typeof value.resume.filename === 'string' &&
      ['pdf', 'docx'].includes(value.resume.file_type) &&
      typeof value.resume.size_bytes === 'number' &&
      typeof value.jobDescription === 'string' && value.jobDescription.length <= 10_000 &&
      (value.jobId === null || typeof value.jobId === 'string') &&
      typeof value.expiresAt === 'number' && value.expiresAt > Date.now()) return value
    clearActiveAnalysis()
  } catch { /* Storage may be unavailable or contain an older, invalid value. */ }
  return null
}

export function saveActiveAnalysis(resume: UploadedResume, jobDescription: string, jobId: string | null): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ resume, jobDescription, jobId, expiresAt: Date.now() + LIFETIME_MS }))
  } catch { /* Analysis still works when browser storage is blocked. */ }
}

export function clearActiveAnalysis(): void {
  try { sessionStorage.removeItem(KEY) } catch { /* Storage is optional. */ }
}
