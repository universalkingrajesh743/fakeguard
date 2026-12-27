"use client"
import React, { useEffect, useState } from "react"
import { getDetectionHistory } from "@/lib/api"
import { DetectionResult } from "@/lib/types"
import { getVerdictColor, getVerdictEmoji, formatDate, truncateText } from "@/lib/utils"
import Link from "next/link"
import { FiClock, FiExternalLink } from "react-icons/fi"

export default function DashboardPage() {
  const [history, setHistory] = useState<DetectionResult[]>([])
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState("")

  useEffect(() => {
    getDetectionHistory()
      .then(setHistory)
      .catch(() => setError("Please login to view your history"))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="w-10 h-10 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin" />
    </div>
  )

  if (error) return (
    <div className="max-w-4xl mx-auto px-4 py-12 text-center">
      <p className="text-gray-400 mb-4">{error}</p>
      <Link href="/login" className="btn-primary px-6 py-2 text-sm">Login to View History</Link>
    </div>
  )

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <h1 className="text-3xl font-bold text-white mb-2">My Dashboard</h1>
      <p className="text-gray-400 mb-8">{history.length} articles checked</p>
      <div className="grid grid-cols-3 gap-4 mb-8">
        {[
          { label: "Fake Detected", count: history.filter((h) => h.verdict === "FAKE").length,      color: "text-red-400"    },
          { label: "Real News",     count: history.filter((h) => h.verdict === "REAL").length,      color: "text-green-400"  },
          { label: "Uncertain",     count: history.filter((h) => h.verdict === "UNCERTAIN").length, color: "text-yellow-400" },
        ].map((s) => (
          <div key={s.label} className="glass-card p-4 text-center">
            <div className={`text-3xl font-black ${s.color}`}>{s.count}</div>
            <div className="text-gray-400 text-xs mt-1">{s.label}</div>
          </div>
        ))}
      </div>
      {history.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <p className="text-4xl mb-4">🔍</p>
          <p className="text-white font-semibold mb-2">No checks yet</p>
          <Link href="/" className="btn-primary px-6 py-2 text-sm mt-4 inline-block">Check an Article</Link>
        </div>
      ) : (
        <div className="space-y-3">
          {history.map((item) => (
            <Link key={item.id} href={`/result/${item.id}`}
              className="glass-card p-4 flex items-center gap-4 border border-white/5 hover:border-indigo-500/30 transition-all group block">
              <span className="text-2xl flex-shrink-0">{getVerdictEmoji(item.verdict)}</span>
              <div className="flex-1 min-w-0">
                <p className="text-white font-medium text-sm group-hover:text-indigo-400 transition-colors">
                  {truncateText(item.input_title || item.input_text, 80)}
                </p>
                <div className="flex items-center gap-3 mt-1">
                  <span className={`text-xs font-bold ${getVerdictColor(item.verdict)}`}>{item.verdict}</span>
                  <span className="text-xs text-gray-500">{item.credibility_score}/100 credibility</span>
                  <span className="flex items-center gap-1 text-xs text-gray-600">
                    <FiClock size={10} />{formatDate(item.created_at)}
                  </span>
                </div>
              </div>
              <FiExternalLink size={14} className="text-gray-600 group-hover:text-indigo-400 flex-shrink-0" />
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
