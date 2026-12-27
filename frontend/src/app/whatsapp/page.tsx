"use client"
import React, { useState } from "react"
import { useRouter } from "next/navigation"
import toast from "react-hot-toast"
import { detectNews } from "@/lib/api"
import { DetectionResult } from "@/lib/types"
import VerdictCard from "@/components/VerdictCard"
import { FiMessageCircle, FiAlertTriangle, FiCheckCircle, FiInfo } from "react-icons/fi"

const EXAMPLE_FORWARDS = [
  {
    label: "Health Claim",
    text:  "URGENT: Drinking hot water with lemon every morning CURES cancer! Doctors dont want you to know this ancient remedy! Share with everyone before they DELETE this message!!!",
  },
  {
    label: "Political",
    text:  "BREAKING: Government secretly adding chemicals to tap water to control population! A whistleblower has leaked documents proving this. Share before mainstream media buries this story!",
  },
  {
    label: "Real News",
    text:  "The Indian government announced a new scheme providing financial assistance of Rs 6000 per year to farmers under PM-KISAN. Eligible farmers can check status on pmkisan.gov.in",
  },
]

export default function WhatsAppPage() {
  const router      = useRouter()
  const [text,      setText]      = useState("")
  const [loading,   setLoading]   = useState(false)
  const [result,    setResult]    = useState<DetectionResult | null>(null)
  const [verifying, setVerifying] = useState(false)

  const handleCheck = async () => {
    if (!text.trim()) {
      toast.error("Please paste a WhatsApp message first")
      return
    }
    setLoading(true)
    setResult(null)
    try {
      const res = await detectNews({
        text:      text.trim(),
        is_public: false,
      })
      setResult(res)
      toast.success("Analysis complete!")
    } catch (err: any) {
      toast.error(err?.response?.data?.error || "Check failed. Try again.")
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = () => {
    if (!result) return
    setVerifying(true)
    router.push(`/result/${result.id}?verify=true`)
  }

  const loadExample = (text: string) => {
    setText(text)
    setResult(null)
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">

      {/* Header */}
      <div className="text-center mb-10">
        <div className="w-16 h-16 bg-gradient-to-br from-green-500 to-emerald-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
          <FiMessageCircle className="text-white text-2xl" />
        </div>
        <h1 className="text-4xl font-black text-white mb-3">
          WhatsApp Forward Detector
        </h1>
        <p className="text-gray-400 text-lg max-w-xl mx-auto">
          Paste any WhatsApp message, forward, or viral text to instantly
          check if it is fake news or misinformation.
        </p>
      </div>

      {/* How To Use */}
      <div className="glass-card p-5 border border-white/5 mb-8">
        <div className="flex items-center gap-2 mb-4">
          <FiInfo className="text-indigo-400" size={16} />
          <h3 className="text-white font-semibold text-sm">How to use</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { step: "1", icon: "📱", text: "Copy the WhatsApp message or forward" },
            { step: "2", icon: "📋", text: "Paste it in the box below" },
            { step: "3", icon: "🔍", text: "Click Check and get instant result" },
          ].map((item) => (
            <div key={item.step} className="flex items-start gap-3">
              <div className="w-6 h-6 bg-indigo-500/20 rounded-full flex items-center justify-center flex-shrink-0">
                <span className="text-indigo-400 text-xs font-bold">{item.step}</span>
              </div>
              <p className="text-gray-400 text-sm">
                <span className="mr-1">{item.icon}</span>
                {item.text}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Main Input Area */}
      <div className="glass-card p-6 border border-white/5 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-white font-semibold">Paste WhatsApp Message</h2>
          <span className="text-xs text-gray-500">{text.length} characters</span>
        </div>

        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste the WhatsApp message or forward here...

Example: SHOCKING! Scientists proved that XYZ causes cancer!! 
Government hiding this truth from you!!! 
Share before they DELETE this!!!"
          rows={8}
          className="input-dark text-sm resize-none mb-4"
        />

        <button
          onClick={handleCheck}
          disabled={loading || !text.trim()}
          className="btn-primary w-full py-4 text-base"
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin inline-block" />
              Analyzing message...
            </span>
          ) : (
            <span className="flex items-center justify-center gap-2">
              <FiMessageCircle size={18} />
              Check This Message
            </span>
          )}
        </button>
      </div>

      {/* Example Forwards */}
      <div className="mb-8">
        <p className="text-gray-500 text-sm mb-3">
          Try these examples:
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {EXAMPLE_FORWARDS.map((ex, i) => (
            <button
              key={i}
              onClick={() => loadExample(ex.text)}
              className="glass-card p-4 border border-white/5 hover:border-indigo-500/30 transition-all text-left group"
            >
              <div className="flex items-center gap-2 mb-2">
                <span className="text-xs font-medium text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded-full">
                  {ex.label}
                </span>
              </div>
              <p className="text-gray-400 text-xs line-clamp-2 group-hover:text-gray-300">
                {ex.text}
              </p>
            </button>
          ))}
        </div>
      </div>

      {/* Result */}
      {result && (
        <div className="animate-fadeIn">
          <h2 className="text-xl font-bold text-white mb-4">Result</h2>
          <VerdictCard
            result={result}
            onVerify={handleVerify}
            isVerifying={verifying}
          />

          {/* Tips Based on Result */}
          <div className="glass-card p-5 border border-white/5 mt-4">
            <h4 className="text-white font-semibold mb-3">
              {result.verdict === "FAKE"
                ? "⚠️ This looks like fake news. What to do:"
                : result.verdict === "REAL"
                ? "✅ This appears to be real. Still be careful:"
                : "🟡 We are not sure. Be cautious:"}
            </h4>
            <ul className="space-y-2">
              {result.verdict === "FAKE" ? [
                "Do not share this message further",
                "Inform the sender politely about misinformation",
                "Report in WhatsApp group if spread widely",
                "Check original sources before believing",
              ] : result.verdict === "REAL" ? [
                "Always verify from original news sources",
                "Check if the information is recent or outdated",
                "Look for official government or organization statements",
                "Even real news can be taken out of context",
              ] : [
                "Search for this topic in trusted news sites",
                "Do not forward until verified",
                "Check government or official websites",
                "Contact a fact-checking organization",
              ].map((tip, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-gray-400">
                  <span className="text-indigo-400 mt-0.5">•</span>
                  {tip}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Common Fake Patterns */}
      <div className="glass-card p-6 border border-white/5 mt-8">
        <h3 className="text-white font-semibold mb-4">
          Common Fake WhatsApp Forward Patterns
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            {
              icon: "🔴",
              title: "ALL CAPS + Excessive !!!",
              desc:  "Real news rarely uses ALL CAPS or multiple exclamation marks",
              isFake: true,
            },
            {
              icon: "🔴",
              title: '"Share before deleted"',
              desc:  "Creates false urgency to spread before people think critically",
              isFake: true,
            },
            {
              icon: "🔴",
              title: "No source mentioned",
              desc:  "Vague claims like 'scientists proved' without naming the study",
              isFake: true,
            },
            {
              icon: "🔴",
              title: "Conspiracy language",
              desc:  '"Government hiding", "Deep state", "They don\'t want you to know"',
              isFake: true,
            },
            {
              icon: "🟢",
              title: "Specific sources cited",
              desc:  "Real news mentions specific organizations, dates, and sources",
              isFake: false,
            },
            {
              icon: "🟢",
              title: "Calm, factual tone",
              desc:  "Real reporting uses neutral language without emotional manipulation",
              isFake: false,
            },
          ].map((item, i) => (
            <div
              key={i}
              className={`flex items-start gap-3 p-3 rounded-xl ${
                item.isFake
                  ? "bg-red-500/5 border border-red-500/20"
                  : "bg-green-500/5 border border-green-500/20"
              }`}
            >
              <span className="text-lg flex-shrink-0">{item.icon}</span>
              <div>
                <p className={`text-sm font-medium ${
                  item.isFake ? "text-red-400" : "text-green-400"
                }`}>
                  {item.title}
                </p>
                <p className="text-gray-500 text-xs mt-0.5">{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}
