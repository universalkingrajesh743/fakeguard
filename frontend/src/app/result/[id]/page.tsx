"use client"
import React, { useEffect, useRef, useState } from "react"
import { useParams, useSearchParams } from "next/navigation"
import { getDetection, verifyNews, getVerification } from "@/lib/api"
import { DetectionResult, VerificationResult } from "@/lib/types"
import VerdictCard from "@/components/VerdictCard"
import VerificationPanel from "@/components/VerificationPanel"
import RelatedArticles from "@/components/RelatedArticles"
import ExplainerPanel from "@/components/ExplainerPanel"
import toast from "react-hot-toast"
import Link from "next/link"

export default function ResultPage() {
  const params       = useParams()
  const searchParams = useSearchParams()
  const id           = Number(params.id)
  const autoVerify   = searchParams.get("verify") === "true"

  const [detection,     setDetection]     = useState<DetectionResult | null>(null)
  const [verification,  setVerification]  = useState<VerificationResult | null>(null)
  const [loadingResult, setLoadingResult] = useState(true)
  const [verifying,     setVerifying]     = useState(false)
  const autoRan = useRef(false)

  useEffect(() => {
    const load = async () => {
      try {
        const d = await getDetection(id)
        setDetection(d)
        try {
          const v = await getVerification(id)
          setVerification(v)
        } catch {
          // No verification yet
        }
      } catch {
        toast.error("Could not load result")
      } finally {
        setLoadingResult(false)
      }
    }
    load()
  }, [id])

  useEffect(() => {
  if (autoVerify && detection && !verification && !autoRan.current) {
    autoRan.current = true
    handleVerify()
  }
}, [autoVerify, detection])

  const handleVerify = async () => {
    if (!detection || verifying) return
    setVerifying(true)
    try {
      toast.loading("Checking 4+ sources simultaneously...")
      const v = await verifyNews({ detection_id: id })
      setVerification(v)
      toast.dismiss()
      toast.success("Verification complete!")
    } catch {
      toast.dismiss()
      toast.error("Verification failed. Check your API keys.")
    } finally {
      setVerifying(false)
    }
  }

  if (loadingResult) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <div className="w-12 h-12 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-400">Loading result...</p>
        </div>
      </div>
    )
  }

  if (!detection) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <p className="text-gray-400 mb-4">Result not found.</p>
          <Link href="/" className="btn-primary px-6 py-2 text-sm">
            Check New Article
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-12 space-y-8">

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Full Analysis Report</h1>
          <p className="text-gray-500 text-sm mt-1">Complete fake news detection analysis</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500 bg-white/5 px-3 py-1 rounded-full">
            ID #{id}
          </span>
          <Link href="/" className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors">
            Check Another →
          </Link>
        </div>
      </div>

      <VerdictCard
        result={detection}
        onVerify={!verification ? handleVerify : undefined}
        isVerifying={verifying}
      />

      {verifying && !verification && (
        <div className="glass-card p-8 text-center border border-white/5">
          <div className="w-10 h-10 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white font-medium mb-2">
            Checking multiple sources simultaneously...
          </p>
          <p className="text-gray-500 text-sm mb-4">This takes 10-20 seconds</p>
          <div className="flex flex-wrap justify-center gap-2">
            {[
              "📰 NewsAPI",
              "🌐 GNews",
              "📚 Wikipedia",
              "✅ Fact Check",
              "🤖 Gemini AI"
            ].map((s) => (
              <span
                key={s}
                className="text-xs bg-white/5 px-3 py-1 rounded-full text-gray-400 animate-pulse"
              >
                {s}
              </span>
            ))}
          </div>
        </div>
      )}

      {verification && (
        <>
          <VerificationPanel result={verification} />
          <RelatedArticles articles={verification.related_articles} />
        </>
      )}

      <ExplainerPanel
        detectionId={detection.id}
        verdict={detection.verdict}
      />

    </div>
  )
}