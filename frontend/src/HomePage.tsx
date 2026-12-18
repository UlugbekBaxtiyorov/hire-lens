import { AnalysisResults } from './AnalysisResults.tsx'
import type { UploadedResume } from './api.ts'
import { ConsentNotice } from './ConsentNotice.tsx'
import { JobDescription } from './JobDescription.tsx'
import { ResumeUpload } from './ResumeUpload.tsx'

type Props = {
  resume: UploadedResume | null
  onResumeChange: (resume: UploadedResume | null) => void
  jobDescription: string
  onJobDescriptionChange: (value: string) => void
  /** Whether the candidate has ticked the privacy notice's consent checkbox (DP-30). */
  consentGiven: boolean
  onConsentChange: (checked: boolean) => void
}

export function HomePage({
  resume,
  onResumeChange,
  jobDescription,
  onJobDescriptionChange,
  consentGiven,
  onConsentChange,
}: Props) {
  return (
    <>
      <header className="app-header">
        <h1>Check your resume</h1>
        <p>HireLens reads it the way an Applicant Tracking System would.</p>
      </header>
      <JobDescription value={jobDescription} onChange={onJobDescriptionChange} />
      <ConsentNotice checked={consentGiven} onChange={onConsentChange} />
      <ResumeUpload consentGiven={consentGiven} onResumeChange={onResumeChange} />
      {resume && <AnalysisResults key={`${resume.id}:${jobDescription}`} resume={resume} jobDescription={jobDescription} />}
    </>
  )
}
