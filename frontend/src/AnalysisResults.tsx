import { useEffect, useState } from 'react'
import { ApiError, getAnalysis, startAnalysis, type AnalysisJob, type UploadedResume } from './api.ts'
import { clearActiveAnalysis, readActiveAnalysis, saveActiveAnalysis } from './activeAnalysis.ts'
import { AtsScore } from './AtsScore.tsx'
import { KeywordMatch } from './KeywordMatch.tsx'
import { HiringChance } from './HiringChance.tsx'
import { Suggestions } from './Suggestions.tsx'
import { Sections } from './Sections.tsx'
import { PreviousResults } from './PreviousResults.tsx'
import { ExtractedText } from './ExtractedText.tsx'

export function AnalysisResults({ resume, jobDescription }: { resume: UploadedResume; jobDescription: string }) {
  const [job, setJob] = useState<AnalysisJob | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>

    async function run() {
      try {
        const saved = readActiveAnalysis()
        const id = saved?.resume.id === resume.id && saved.jobDescription === jobDescription ? saved.jobId : null
        const current = id
          ? await getAnalysis(id, controller.signal)
          : await startAnalysis(resume.id, jobDescription, controller.signal)
        if (controller.signal.aborted) return
        if (!id) saveActiveAnalysis(resume, jobDescription, current.id)
        setJob(current)
        if (current.status === 'running') timer = setTimeout(poll, 500, current.id)
      } catch (reason) { fail(reason) }
    }

    async function poll(id: string) {
      try {
        const current = await getAnalysis(id, controller.signal)
        if (controller.signal.aborted) return
        setJob(current)
        if (current.status === 'running') timer = setTimeout(poll, 500, id)
      } catch (reason) { fail(reason) }
    }

    function fail(reason: unknown) {
      if (controller.signal.aborted) return
      if (reason instanceof ApiError && reason.status === 404) {
        clearActiveAnalysis()
        setMissing(true)
        setError('This analysis has expired or is no longer available. Please upload your resume again.')
      } else {
        setError(reason instanceof Error ? reason.message : 'Could not load analysis. Please try again.')
      }
    }

    // Debounce edits and avoid creating duplicate jobs during StrictMode's setup check.
    timer = setTimeout(run, 400)
    return () => { controller.abort(); clearTimeout(timer) }
  }, [resume.id, resume, jobDescription, attempt])

  function retry() {
    // A connection failure should re-read the same job; a failed job needs a new one.
    if (job?.status === 'failed' || job?.status === 'timed_out') {
      saveActiveAnalysis(resume, jobDescription, null)
    }
    setJob(null)
    setError('')
    setMissing(false)
    setAttempt(value => value + 1)
  }

  if (error || job?.error) return (
    <section className="mt-8" aria-label="Analysis status">
      <p className="message is-error" role="alert">{error || job?.error?.message}</p>
      {!missing && <button type="button" className="upload-button" onClick={retry}>Try again</button>}
    </section>
  )

  if (!job?.result) return (
    <section className="mt-8" aria-label="Analysis progress">
      <p role="status">{job?.steps.find(step => step.status === 'running')?.title ?? 'Preparing analysis'}…</p>
      <progress value={job?.progress ?? 0} max={100} aria-label="Analysis progress" />
    </section>
  )

  const result = job.result
  return <>
    <p className="message is-success" role="status">Results for {resume.filename} are saved for this tab. You can refresh this page.</p>
    {result.used_ocr && <p className="message is-info" role="note">Text was recovered from a scan. Check the text preview for recognition mistakes. A text-based PDF or DOCX is still the better choice for an ATS application.</p>}
    <AtsScore resume={resume} result={result.ats_score} />
    <KeywordMatch resume={resume} jobDescription={jobDescription} result={result.keyword_match} />
    <HiringChance resume={resume} jobDescription={jobDescription} result={result.hiring_chance} />
    <Suggestions resume={resume} jobDescription={jobDescription} result={result.suggestions} />
    <PreviousResults resume={resume} jobDescription={jobDescription} />
    <Sections resume={resume} result={result.sections} />
    <ExtractedText resume={resume} />
  </>
}
