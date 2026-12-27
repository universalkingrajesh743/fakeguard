"use client"
import React from "react"
import { DetectionResult } from "@/lib/types"
import { getVerdictColor, getVerdictBg, getVerdictEmoji, getScoreColor } from "@/lib/utils"
import { FiClock, FiGlobe, FiUser, FiExternalLink } from "react-icons/fi"

interface Props {
  result: DetectionResult
  onVerify?: () => void
  isVerifying?: boolean
}

export default function VerdictCard({ result, onVerify, isVerifying }: Props) {
  const verdictColor = getVerdictColor(result.verdict)
  const verdictBg    = getVerdictBg(result.verdict)
  const emoji        = getVerdictEmoji(result.verdict)
  const score        = result.credibility_score
  const scoreColor   = getScoreColor(score)
  const scoreLabel   =
    score >= 75 ? "Highly Credible" :
    score >= 50 ? "Somewhat Credible" :
    score >= 25 ? "Low Credibility" : "Very Low Credibility"
  const barColor =
    result.verdict === "FAKE" ? "linear-gradient(90deg,#ef4444,#f97316)" :
    result.verdict === "REAL" ? "linear-gradient(90deg,#22c55e,#16a34a)" :
                                "linear-gradient(90deg,#eab308,#ca8a04)"
  const circ = 2 * Math.PI * 68
  const offset = circ - (score / 100) * circ

  return (
    <div className={`glass-card p-6 border animate-fadeIn ${verdictBg}`}>
      <div className="flex flex-col md:flex-row items-center gap-8 mb-8">
        <div className="flex-1 text-center md:text-left">
          <div className="flex items-center justify-center md:justify-start gap-3 mb-3">
            <span className="text-4xl">{emoji}</span>
            <div>
              <p className="text-gray-400 text-sm uppercase tracking-wider font-medium">Our Verdict</p>
              <h2 className={`text-4xl font-black ${verdictColor}`}>{result.verdict}</h2>
            </div>
          </div>
          <div className="mt-4">
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span>Model Confidence</span>
              <span>{(result.confidence * 100).toFixed(1)}%</span>
            </div>
            <div className="h-2 bg-white/10 rounded-full overflow-hidden">
              <div className="h-full rounded-full transition-all duration-700"
                style={{ width: `${result.confidence * 100}%`, background: barColor }} />
            </div>
          </div>
          <div className="mt-4 space-y-2">
            <div>
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>Real Probability</span>
                <span>{(result.real_probability * 100).toFixed(1)}%</span>
              </div>
              <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                <div className="h-full bg-green-500 rounded-full"
                  style={{ width: `${result.real_probability * 100}%` }} />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>Fake Probability</span>
                <span>{(result.fake_probability * 100).toFixed(1)}%</span>
              </div>
              <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                <div className="h-full bg-red-500 rounded-full"
                  style={{ width: `${result.fake_probability * 100}%` }} />
              </div>
            </div>
          </div>
        </div>
        <div className="flex flex-col items-center gap-3 flex-shrink-0">
          <div className="relative w-40 h-40">
            <svg width="160" height="160" viewBox="0 0 160 160"
              style={{ transform: "rotate(-90deg)" }}>
              <circle cx="80" cy="80" r="68" fill="none"
                stroke="rgba(255,255,255,0.05)" strokeWidth="10" />
              <circle cx="80" cy="80" r="68" fill="none"
                stroke={scoreColor} strokeWidth="10" strokeLinecap="round"
                strokeDasharray={circ} strokeDashoffset={offset}
                style={{ transition: "stroke-dashoffset 0.8s ease",
                  filter: `drop-shadow(0 0 8px ${scoreColor})` }} />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-4xl font-bold" style={{ color: scoreColor }}>{score}</span>
              <span className="text-xs text-gray-500 mt-1">/ 100</span>
            </div>
          </div>
          <div className="text-center">
            <p className="text-sm font-semibold" style={{ color: scoreColor }}>{scoreLabel}</p>
            <p className="text-xs text-gray-500 mt-1">Credibility Score</p>
          </div>
        </div>
      </div>
      {result.input_title && (
        <div className="border-t border-white/5 pt-5 mb-5 space-y-2">
          <h3 className="text-white font-semibold text-lg">{result.input_title}</h3>
          <div className="flex flex-wrap gap-4 text-sm text-gray-400">
            {result.input_source && (
              <span className="flex items-center gap-1">
                <FiGlobe size={12} />{result.input_source}
              </span>
            )}
            {result.article_author && (
              <span className="flex items-center gap-1">
                <FiUser size={12} />{result.article_author}
              </span>
            )}
            <span className="flex items-center gap-1">
              <FiClock size={12} />{result.processing_time_ms}ms
            </span>
          </div>
          {result.input_url && (
            <a href={result.input_url} target="_blank" rel="noopener noreferrer"
              className="flex items-center gap-1 text-indigo-400 hover:text-indigo-300 text-sm">
              <FiExternalLink size={12} />View Original Article
            </a>
          )}
        </div>
      )}
      {onVerify && (
        <button onClick={onVerify} disabled={isVerifying}
          className="w-full btn-primary py-3 flex items-center justify-center gap-2">
          {isVerifying
            ? <span>Checking 4+ Sources...</span>
            : <span>Verify with Multi-Source Check</span>}
        </button>
      )}
    </div>
  )
}
