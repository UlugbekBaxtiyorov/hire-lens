import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  getAtsScore,
  startAnalysis,
  getAnalysis,
  ApiError,
  getResumeSections,
  getHiringChance,
  getHistory,
  getResumeText,
  getSuggestions,
  matchKeywords,
  recordResults,
  uploadResume,
  type UploadedResume,
} from './api.ts'
import App from './App.tsx'

vi.mock('./api.ts', async (importOriginal) => ({
  ...await importOriginal<typeof import('./api.ts')>(),
  startAnalysis: vi.fn(),
  getAnalysis: vi.fn(),
  uploadResume: vi.fn(),
  getAtsScore: vi.fn(),
  getResumeSections: vi.fn(),
  getResumeText: vi.fn(),
  getHiringChance: vi.fn(),
  matchKeywords: vi.fn(),
  getSuggestions: vi.fn(),
  recordResults: vi.fn(),
  getHistory: vi.fn(),
  clearHistory: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  getAccount: vi.fn(),
  updateProfile: vi.fn(),
  getGoogleLoginStatus: vi.fn().mockResolvedValue({ enabled: false }),
  GOOGLE_LOGIN_URL: '/api/auth/google/start',
}))

const stored: UploadedResume = {
  id: 'abc',
  filename: 'resume.pdf',
  file_type: 'pdf',
  size_bytes: 8,
}

const pdf = () => new File(['%PDF-1.7'], 'resume.pdf', { type: 'application/pdf' })

function renderApp(path = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    sessionStorage.clear()
    vi.mocked(uploadResume).mockResolvedValue(stored)
    vi.mocked(getAtsScore).mockResolvedValue({
      id: 'abc',
      score: 90,
      max_score: 100,
      deductions: [],
    })
    vi.mocked(getResumeText).mockResolvedValue({ id: 'abc', text: 'Jane Doe' })
    vi.mocked(getResumeSections).mockResolvedValue({
      id: 'abc',
      sections: [{ name: 'contact', heading: null, text: 'jane@example.com' }],
      missing: ['summary', 'experience', 'education', 'skills'],
    })
    vi.mocked(getHiringChance).mockResolvedValue({
      id: 'abc',
      percentage: 64,
      level: 'Medium',
      factors: [],
    })
    vi.mocked(matchKeywords).mockReset()
    vi.mocked(matchKeywords).mockResolvedValue({
      id: 'abc',
      percentage: 0,
      matched: [],
      missing: ['Backend'],
      explanation: '0 of the 1 keywords in the job description were found in your resume.',
    })
    vi.mocked(getSuggestions).mockResolvedValue({ id: 'abc', suggestions: [] })
    vi.mocked(recordResults).mockResolvedValue({ history_id: 'h1', entries: [], comparison: null })
    vi.mocked(getHistory).mockResolvedValue({ history_id: 'h1', entries: [], comparison: null })
    const completed = (description = '') => ({
      id: 'saved-job', resume_id: stored.id, status: 'done' as const, progress: 100, steps: [], error: null,
      result: {
        ats_score: { id: 'abc', score: 90, max_score: 100, deductions: [] },
        sections: { id: 'abc', sections: [], missing: [] },
        keyword_match: description ? { id: 'abc', percentage: 0, matched: [], missing: ['Backend'], explanation: 'Missing Backend' } : null,
        hiring_chance: { id: 'abc', percentage: 64, level: 'Medium' as const, factors: [] },
        suggestions: { id: 'abc', suggestions: [] },
      },
    })
    vi.mocked(startAnalysis).mockImplementation(async (_id, description) => completed(description))
    vi.mocked(getAnalysis).mockResolvedValue(completed())
    localStorage.clear()
  })

  it('shows the product name and opens on the landing page', () => {
    renderApp()

    expect(screen.getByRole('link', { name: 'HireLens.' })).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 1, name: 'See your resume the way an ATS does.' }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('textbox', { name: 'Job description' })).not.toBeInTheDocument()
  })

  it('opens every page from the navigation bar', async () => {
    const user = userEvent.setup()
    renderApp()

    await user.click(screen.getByRole('link', { name: 'Check' }))
    expect(screen.getByRole('heading', { name: 'Check your resume' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Job description' })).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'History' }))
    expect(screen.getByRole('heading', { name: 'Previous results' })).toBeInTheDocument()
    expect(screen.queryByRole('textbox', { name: 'Job description' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Profile' }))
    expect(screen.getByRole('heading', { name: 'Your profile' })).toBeInTheDocument()

    const nav = screen.getByRole('navigation', { name: 'Main' })
    await user.click(within(nav).getByRole('link', { name: 'Log in' }))
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Home' }))
    expect(screen.getByRole('heading', { level: 1, name: /See your resume/ })).toBeInTheDocument()
  })

  it('keeps the results after a visit to another page', async () => {
    const user = userEvent.setup()
    renderApp('/check')

    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))
    await user.upload(screen.getByLabelText('Resume file'), pdf())
    expect(await screen.findByText('Jane Doe')).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Profile' }))
    await user.click(screen.getByRole('link', { name: 'Check' }))

    expect(await screen.findByText('Jane Doe')).toBeInTheDocument()
  })

  it('analyses the resume when the job description is left empty', async () => {
    const user = userEvent.setup()
    renderApp('/check')

    expect(screen.getByRole('textbox', { name: 'Job description' })).toHaveValue('')
    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))
    await user.upload(screen.getByLabelText('Resume file'), pdf())

    expect(await screen.findByText('Jane Doe')).toBeInTheDocument()
    expect(startAnalysis).toHaveBeenCalledWith('abc', '', expect.any(AbortSignal))
    expect(getAtsScore).not.toHaveBeenCalled()
    expect(screen.getByText(/No job description was given/)).toBeInTheDocument()
    expect(matchKeywords).not.toHaveBeenCalled()
    expect(
      await screen.findByLabelText('Medium hiring chance, 64%', {}, { timeout: 2000 }),
    ).toBeInTheDocument()
    expect(getHiringChance).not.toHaveBeenCalled()
  })

  it('keeps the pasted job description when another resume is uploaded', async () => {
    const user = userEvent.setup()
    renderApp('/check')
    const box = screen.getByRole('textbox', { name: 'Job description' })

    await user.click(box)
    await user.paste('Backend developer')
    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))
    await user.upload(screen.getByLabelText('Resume file'), pdf())

    expect(await screen.findByText('resume.pdf uploaded.')).toBeInTheDocument()
    expect(box).toHaveValue('Backend developer')
    expect(
      await screen.findByRole('list', { name: 'Missing keywords' }, { timeout: 2000 }),
    ).toHaveTextContent('Backend')
    expect(startAnalysis).toHaveBeenCalledWith('abc', 'Backend developer', expect.any(AbortSignal))
    expect(matchKeywords).not.toHaveBeenCalled()
  })

  it('restores the same saved result after a full page remount without starting another analysis', async () => {
    const user = userEvent.setup()
    const first = renderApp('/check')
    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))
    await user.upload(screen.getByLabelText('Resume file'), pdf())
    expect(await screen.findByLabelText('90 out of 100')).toBeInTheDocument()
    first.unmount()

    renderApp('/check')
    expect(await screen.findByLabelText('90 out of 100')).toBeInTheDocument()
    expect(getAnalysis).toHaveBeenCalledWith('saved-job', expect.any(AbortSignal))
    expect(startAnalysis).toHaveBeenCalledTimes(1)
    expect(getAtsScore).not.toHaveBeenCalled()
  })

  it('clears expired job recovery metadata and asks for a new upload', async () => {
    sessionStorage.setItem('hirelens-active-analysis', JSON.stringify({
      resume: stored, jobDescription: '', jobId: 'expired', expiresAt: Date.now() + 60_000,
    }))
    vi.mocked(getAnalysis).mockRejectedValue(new ApiError('Not found', 404))
    renderApp('/check')
    expect(await screen.findByRole('alert')).toHaveTextContent('Please upload your resume again')
    expect(sessionStorage.getItem('hirelens-active-analysis')).toBeNull()
    expect(startAnalysis).not.toHaveBeenCalled()
  })

  it('polls an unfinished job after refresh without resubmitting it', async () => {
    sessionStorage.setItem('hirelens-active-analysis', JSON.stringify({
      resume: stored, jobDescription: '', jobId: 'saved-job', expiresAt: Date.now() + 60_000,
    }))
    vi.mocked(getAnalysis).mockResolvedValueOnce({
      id: 'saved-job', resume_id: stored.id, status: 'running', progress: 25,
      steps: [{ name: 'scoring', title: 'Scoring your resume', status: 'running', duration_ms: null }],
      result: null, error: null,
    })
    renderApp('/check')
    expect(await screen.findByText('Scoring your resume…')).toBeInTheDocument()
    expect(await screen.findByLabelText('90 out of 100')).toBeInTheDocument()
    expect(startAnalysis).not.toHaveBeenCalled()
  })

  it('explains when a result was recovered from a scan', async () => {
    vi.mocked(startAnalysis).mockImplementationOnce(async () => {
      const job = await getAnalysis('fixture')
      return { ...job, result: job.result ? { ...job.result, used_ocr: true } : null }
    })
    const user = userEvent.setup()
    renderApp('/check')
    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))
    await user.upload(screen.getByLabelText('Resume file'), pdf())
    expect(await screen.findByRole('note')).toHaveTextContent('Text was recovered from a scan')
    expect(screen.getByRole('note')).toHaveTextContent('Check the text preview')
  })

  it('blocks the upload until the privacy notice is accepted (DP-30)', async () => {
    const user = userEvent.setup()
    renderApp('/check')

    expect(screen.getByRole('button', { name: 'Choose a file' })).toBeDisabled()
    fireEvent.drop(screen.getByTestId('dropzone'), {
      dataTransfer: { files: [new File(['%PDF-1.7'], 'resume.pdf', { type: 'application/pdf' })] },
    })
    expect(
      await screen.findByText(/accept the privacy notice above before uploading/i),
    ).toBeInTheDocument()
    expect(uploadResume).not.toHaveBeenCalled()

    await user.click(screen.getByRole('checkbox', { name: /privacy notice/ }))

    expect(screen.getByRole('button', { name: 'Choose a file' })).toBeEnabled()
    await user.upload(
      screen.getByLabelText('Resume file'),
      new File(['%PDF-1.7'], 'resume.pdf', { type: 'application/pdf' }),
    )
    expect(await screen.findByText('resume.pdf uploaded.')).toBeInTheDocument()
  })
})
