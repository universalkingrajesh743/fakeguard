"use client"
import React, { useState } from "react"
import { FiLink, FiFileText, FiSend } from "react-icons/fi"

interface Props {
  onSubmit: (data: { text?: string; url?: string; title?: string }) => void
  isLoading: boolean
}

export default function DetectionForm({ onSubmit, isLoading }: Props) {
  const [mode,  setMode]  = useState<"text" | "url">("text")
  const [text,  setText]  = useState("")
  const [url,   setUrl]   = useState("")
  const [title, setTitle] = useState("")

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (mode === "text" && !text.trim()) return
    if (mode === "url"  && !url.trim())  return
    onSubmit(mode === "text"
      ? { text: text.trim(), title: title.trim() }
      : { url: url.trim() })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="flex bg-white/5 rounded-xl p-1 gap-1">
        <button type="button" onClick={() => setMode("text")}
          className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-all ${
            mode === "text" ? "bg-indigo-600 text-white" : "text-gray-400 hover:text-white"}`}>
          <FiFileText size={14} />Paste Text
        </button>
        <button type="button" onClick={() => setMode("url")}
          className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-all ${
            mode === "url" ? "bg-indigo-600 text-white" : "text-gray-400 hover:text-white"}`}>
          <FiLink size={14} />Paste URL
        </button>
      </div>
      {mode === "text" && (
        <div className="space-y-3">
          <input type="text" placeholder="Article headline (optional)"
            value={title} onChange={(e) => setTitle(e.target.value)}
            className="input-dark text-sm" />
          <textarea
            placeholder="Paste the news article text, WhatsApp forward, or social media post here..."
            value={text} onChange={(e) => setText(e.target.value)}
            rows={7} className="input-dark text-sm resize-none" required />
          <div className="flex justify-between text-xs text-gray-500">
            <span>{text.length} characters</span>
            <span>Min. 50 characters recommended</span>
          </div>
        </div>
      )}
      {mode === "url" && (
        <div className="space-y-3">
          <input type="url" placeholder="https://news-website.com/article-url"
            value={url} onChange={(e) => setUrl(e.target.value)}
            className="input-dark text-sm" required />
          <div className="glass-card p-4 border border-white/5">
            <p className="text-xs text-gray-400 font-medium mb-2">Supported Sources:</p>
            <div className="flex flex-wrap gap-2">
              {["Times of India","NDTV","BBC","Reuters","The Hindu","CNN"].map((s) => (
                <span key={s} className="text-xs bg-white/5 px-2 py-1 rounded-full text-gray-400">{s}</span>
              ))}
            </div>
          </div>
        </div>
      )}
      <button type="submit"
        disabled={isLoading || (mode === "text" ? !text.trim() : !url.trim())}
        className="btn-primary w-full py-4 text-base flex items-center justify-center gap-2">
        {isLoading ? (
          <span className="flex items-center gap-2">
            <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin inline-block" />
            Analyzing with AI...
          </span>
        ) : (
          <span className="flex items-center gap-2">
            <FiSend size={16} />Detect Fake News
          </span>
        )}
      </button>
    </form>
  )
}
