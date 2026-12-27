"use client"
import React, { useState } from "react"
import { explainDetection } from "@/lib/api"
import { FiInfo, FiAlertTriangle, FiCheckCircle } from "react-icons/fi"

interface Props {
  detectionId: number
  verdict: string
}

export default function ExplainerPanel({ detectionId, verdict }: Props) {
  const [data,     setData]     = useState<any>(null)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState("")

  const handleExplain = async () => {
    setLoading(true)
    setError("")
    try {
      const res = await explainDetection(detectionId)
      setData(res)
    } catch {
      setError("Could not generate explanation. Try again.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="glass-card p-6 border border-white/5">
      <div className="flex items-center gap-2 mb-4">
        <FiInfo className="text-indigo-400" size={18} />
        <h4 className="text-white font-semibold">Why did AI say this?</h4>
      </div>

      {!data && !loading && (
        <div className="text-center py-4">
          <p className="text-gray-400 text-sm mb-4">
            See which words most influenced the AI verdict
          </p>
          <button
            onClick={handleExplain}
            className="btn-primary px-6 py-2.5 text-sm"
          >
            Generate Explanation
          </button>
        </div>
      )}

      {loading && (
        <div className="text-center py-6">
          <div className="w-8 h-8 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mx-auto mb-3" />
          <p className="text-gray-400 text-sm">Analyzing word importance...</p>
          <p className="text-gray-600 text-xs mt-1">This takes 15-30 seconds</p>
        </div>
      )}

      {error && (
        <p className="text-red-400 text-sm text-center">{error}</p>
      )}

      {data && (
        <div className="space-y-5 animate-fadeIn">
          <p className="text-gray-400 text-sm">{data.summary}</p>

          {data.fake_indicator_words?.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <FiAlertTriangle className="text-red-400" size={14} />
                <p className="text-red-400 text-sm font-medium">
                  Fake News Indicators
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {data.fake_indicator_words.map((word: string, i: number) => (
                  <span key={i}
                    className="px-3 py-1.5 bg-red-500/20 border border-red-500/30 rounded-lg text-red-300 text-sm font-medium">
                    {word}
                  </span>
                ))}
              </div>
            </div>
          )}

          {data.real_indicator_words?.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <FiCheckCircle className="text-green-400" size={14} />
                <p className="text-green-400 text-sm font-medium">
                  Credibility Indicators
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {data.real_indicator_words.map((word: string, i: number) => (
                  <span key={i}
                    className="px-3 py-1.5 bg-green-500/20 border border-green-500/30 rounded-lg text-green-300 text-sm font-medium">
                    {word}
                  </span>
                ))}
              </div>
            </div>
          )}

          {data.word_scores?.length > 0 && (
            <div>
              <p className="text-gray-500 text-xs mb-3">
                Word Impact Scores (higher = more influential)
              </p>
              <div className="space-y-2">
                {data.word_scores.slice(0, 8).map((item: any, i: number) => (
                  <div key={i} className="flex items-center gap-3">
                    <span className="text-xs text-gray-400 w-24 truncate">
                      {item.word}
                    </span>
                    <div className="flex-1 h-2 bg-white/10 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-500"
                        style={{
                          width:      `${Math.min(item.score * 500, 100)}%`,
                          background: item.direction === "fake" ? "#ef4444" : "#22c55e",
                        }}
                      />
                    </div>
                    <span className={`text-xs w-12 text-right ${
                      item.direction === "fake" ? "text-red-400" : "text-green-400"
                    }`}>
                      {item.direction === "fake" ? "FAKE" : "REAL"}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <p className="text-gray-600 text-xs">
            Analyzed {data.total_words_analyzed} unique words
          </p>
        </div>
      )}
    </div>
  )
}
