export type Verdict = "FAKE" | "REAL" | "UNCERTAIN"

export interface DetectionResult {
  id: number
  verdict: Verdict
  confidence: number
  fake_probability: number
  real_probability: number
  credibility_score: number
  verdict_color: string
  is_fake: boolean
  input_title: string
  input_url: string | null
  input_source: string
  input_type: string
  article_author: string
  article_published: string | null
  article_image_url: string
  article_description: string
  processing_time_ms: number
  is_public: boolean
  created_at: string
}

export type VerificationVerdict =
  | "CONFIRMED_FAKE"
  | "LIKELY_FAKE"
  | "UNVERIFIED"
  | "LIKELY_REAL"
  | "CONFIRMED_REAL"

export interface RelatedArticle {
  title: string
  source: string
  url: string
  published: string
  description: string
  is_trusted?: boolean
}

export interface VerificationResult {
  id: number
  overall_verdict: VerificationVerdict
  verdict_color: string
  combined_score: number
  sources_say_fake: number
  sources_say_real: number
  total_sources: number
  source_summary: string
  related_articles: RelatedArticle[]
  newsapi_result: any
  gnews_result: any
  wikipedia_result: any
  factcheck_result: any
  gemini_result: any
  verification_time_ms: number
  verified_at: string
}

export interface User {
  id: number
  email: string
  username: string
  full_name: string
  credibility_score: number
  credibility_level: string
  total_checks: number
}

export interface DetectionRequest {
  text?: string
  url?: string
  title?: string
  is_public?: boolean
}

export interface VerifyRequest {
  detection_id?: number
  text?: string
  title?: string
}
