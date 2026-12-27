"use client"
import React, { useState } from "react"
import { useRouter } from "next/navigation"
import toast from "react-hot-toast"
import { detectNews } from "@/lib/api"
import { DetectionResult } from "@/lib/types"
import DetectionForm from "@/components/DetectionForm"
import VerdictCard from "@/components/VerdictCard"
import { FiShield, FiZap, FiGlobe, FiCpu } from "react-icons/fi"

export default function HomePage() {
  const router      = useRouter()
  const [loading,   setLoading]   = useState(false)
  const [result,    setResult]    = useState<DetectionResult | null>(null)
  const [verifying, setVerifying] = useState(false)

  const handleDetect = async (data: { text?: string; url?: string; title?: string }) => {
    setLoading(true)
    setResult(null)
    try {
      const res = await detectNews({ ...data, is_public: true })
      setResult(res)
      toast.success("Analysis complete!")
      setTimeout(() => document.getElementById("result")?.scrollIntoView({ behavior: "smooth" }), 100)
    } catch (err: any) {
      toast.error(err?.response?.data?.error || "Analysis failed. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    if (!result) return
    setVerifying(true)
    router.push(`/result/${result.id}?verify=true`)
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-12">
      <div className="text-center mb-12">
        <div className="inline-flex items-center gap-2 bg-indigo-500/10 border border-indigo-500/20 rounded-full px-4 py-2 text-sm text-indigo-400 mb-6">
          <FiZap size={14} />AI-Powered Fake News Detection
        </div>
        <h1 className="text-5xl md:text-7xl font-black mb-6 leading-tight">
          Is it <span className="gradient-text">Fake News</span>?
        </h1>
        <p className="text-gray-400 text-xl max-w-2xl mx-auto leading-relaxed">
          Instantly detect fake news using DistilBERT AI and cross-verification with 80,000+ real news sources.
        </p>
        <div className="flex flex-wrap justify-center gap-8 mt-8 mb-12">
          {[
            { icon: <FiCpu />,    label: "AI Model",       value: "DistilBERT" },
            { icon: <FiGlobe />,  label: "News Sources",   value: "80,000+" },
            { icon: <FiShield />, label: "Fact Checkers",  value: "10+" },
            { icon: <FiZap />,    label: "Speed",          value: "< 3 sec" },
          ].map((s, i) => (
            <div key={i} className="text-center">
              <div className="text-indigo-400 flex justify-center mb-1">{s.icon}</div>
              <div className="text-white font-bold">{s.value}</div>
              <div className="text-gray-500 text-xs">{s.label}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-6">Check an Article</h2>
          <DetectionForm onSubmit={handleDetect} isLoading={loading} />
        </div>
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-white mb-2">How It Works</h2>
          {[
            { step: "01", icon: "📝", title: "Paste Text or URL",   desc: "Enter any news article, WhatsApp forward, tweet, or Facebook post" },
            { step: "02", icon: "🤖", title: "AI Analysis",         desc: "DistilBERT analyzes writing patterns, emotional manipulation, and linguistic cues" },
            { step: "03", icon: "🔍", title: "Multi-Source Verify", desc: "Cross-check with NewsAPI, Wikipedia, Google Fact Check, and Gemini AI" },
            { step: "04", icon: "📊", title: "Get Full Report",     desc: "See verdict, credibility score, related articles, and why it may be fake" },
          ].map((item) => (
            <div key={item.step} className="glass-card p-4 flex items-start gap-4 border border-white/5 hover:border-indigo-500/30 transition-colors">
              <div className="text-2xl flex-shrink-0">{item.icon}</div>
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs text-indigo-400 font-bold">STEP {item.step}</span>
                  <h3 className="text-white font-semibold text-sm">{item.title}</h3>
                </div>
                <p className="text-gray-400 text-sm">{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {result && (
        <div id="result" className="mt-12 animate-fadeIn">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-2xl font-bold text-white">Detection Result</h2>
            <button onClick={() => router.push(`/result/${result.id}`)}
              className="text-sm text-indigo-400 hover:text-indigo-300">
              View Full Report →
            </button>
          </div>
          <VerdictCard result={result} onVerify={handleVerify} isVerifying={verifying} />
        </div>
      )}
    </div>
  )
}
