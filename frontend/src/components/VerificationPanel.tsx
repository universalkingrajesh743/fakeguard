"use client"
import React from "react"
import { VerificationResult } from "@/lib/types"
import { getVerificationColor, getVerificationBg } from "@/lib/utils"
import { FiCheck, FiX, FiAlertCircle, FiExternalLink } from "react-icons/fi"

function SourceCard({ name, icon, data }: { name: string; icon: string; data: any }) {
  if (!data) return null
  const signal   = data.signal || "unavailable"
  const goodSigs = ["found","verified","fact_checked_true","highly_verified","partially_verified","likely_real","confirmed_real"]
  const badSigs  = ["fact_checked_false","not_found","confirmed_fake","likely_fake"]
  const isGood   = goodSigs.includes(signal)
  const isBad    = badSigs.includes(signal)
  return (
    <div className={`glass-card p-4 border ${isBad ? "border-red-500/30 bg-red-500/5" : isGood ? "border-green-500/30 bg-green-500/5" : "border-white/10"}`}>
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <span className="text-xl">{icon}</span>
          <span className="font-semibold text-sm text-white">{name}</span>
        </div>
        <div className={`w-6 h-6 rounded-full flex items-center justify-center ${isBad ? "bg-red-500/20" : isGood ? "bg-green-500/20" : "bg-yellow-500/20"}`}>
          {isBad ? <FiX size={12} className="text-red-400" /> :
           isGood ? <FiCheck size={12} className="text-green-400" /> :
           <FiAlertCircle size={12} className="text-yellow-400" />}
        </div>
      </div>
      <p className="text-xs text-gray-400 leading-relaxed">{data.explanation || "No information available"}</p>
      {name === "Gemini AI" && data.fake_indicators?.length > 0 && (
        <div className="mt-3">
          <p className="text-xs text-red-400 font-medium mb-1">Fake Indicators:</p>
          <ul className="space-y-1">
            {data.fake_indicators.slice(0, 3).map((ind: string, i: number) => (
              <li key={i} className="text-xs text-gray-400 flex items-start gap-1">
                <span className="text-red-400 mt-0.5">•</span>{ind}
              </li>
            ))}
          </ul>
        </div>
      )}
      {name === "Fact Check" && data.fact_checks?.length > 0 && (
        <div className="mt-3 space-y-2">
          {data.fact_checks.slice(0, 2).map((fc: any, i: number) => (
            <div key={i} className="bg-white/5 rounded-lg p-2">
              <p className="text-xs text-gray-300 mb-1">{fc.claim?.slice(0, 80)}...</p>
              <div className="flex items-center justify-between">
                <span className={`text-xs font-bold ${fc.is_false ? "text-red-400" : "text-green-400"}`}>{fc.rating}</span>
                <span className="text-xs text-gray-500">{fc.publisher}</span>
              </div>
              {fc.review_url && (
                <a href={fc.review_url} target="_blank" rel="noopener noreferrer"
                  className="text-xs text-indigo-400 flex items-center gap-1 mt-1">
                  <FiExternalLink size={10} />Read fact-check
                </a>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function VerificationPanel({ result }: { result: VerificationResult }) {
  const verdictColor = getVerificationColor(result.overall_verdict)
  const verdictBg    = getVerificationBg(result.overall_verdict)
  const labels: Record<string, string> = {
    CONFIRMED_FAKE: "Confirmed Fake",
    LIKELY_FAKE:    "Likely Fake",
    UNVERIFIED:     "Unverified",
    LIKELY_REAL:    "Likely Real",
    CONFIRMED_REAL: "Confirmed Real",
  }
  const scoreColor =
    result.combined_score >= 60 ? "#22c55e" :
    result.combined_score >= 40 ? "#eab308" : "#ef4444"

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className={`glass-card p-6 border ${verdictBg}`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <p className="text-gray-400 text-sm mb-1">Multi-Source Verification</p>
            <h3 className={`text-3xl font-black ${verdictColor}`}>{labels[result.overall_verdict]}</h3>
            <p className="text-gray-400 text-sm mt-2">{result.source_summary}</p>
          </div>
          <div className="text-center">
            <div className="text-5xl font-black" style={{ color: scoreColor }}>{result.combined_score}</div>
            <p className="text-gray-500 text-xs">Combined Score</p>
          </div>
        </div>
        {result.total_sources > 0 && (
          <div className="mt-5">
            <div className="flex justify-between text-xs text-gray-400 mb-1">
              <span>{result.sources_say_fake} say FAKE</span>
              <span>{result.sources_say_real} say REAL</span>
            </div>
            <div className="h-3 bg-white/10 rounded-full overflow-hidden flex">
              {result.sources_say_fake > 0 && (
                <div className="h-full bg-red-500 transition-all duration-700"
                  style={{ width: `${(result.sources_say_fake / result.total_sources) * 100}%` }} />
              )}
              {result.sources_say_real > 0 && (
                <div className="h-full bg-green-500 transition-all duration-700"
                  style={{ width: `${(result.sources_say_real / result.total_sources) * 100}%` }} />
              )}
            </div>
          </div>
        )}
        <p className="text-gray-600 text-xs mt-3">
          Verified in {(result.verification_time_ms / 1000).toFixed(1)}s across {result.total_sources} sources
        </p>
      </div>
      <div>
        <h4 className="text-white font-semibold mb-4">Source Breakdown</h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <SourceCard name="NewsAPI"    icon="📰" data={result.newsapi_result}   />
          <SourceCard name="GNews"      icon="🌐" data={result.gnews_result}     />
          <SourceCard name="Wikipedia"  icon="📚" data={result.wikipedia_result} />
          <SourceCard name="Fact Check" icon="✅" data={result.factcheck_result} />
          {result.gemini_result && (
            <div className="md:col-span-2">
              <SourceCard name="Gemini AI" icon="🤖" data={result.gemini_result} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
