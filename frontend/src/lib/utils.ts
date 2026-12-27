import { Verdict, VerificationVerdict } from "./types"

export const getVerdictColor = (verdict: Verdict): string => {
  if (verdict === "FAKE")      return "text-red-400"
  if (verdict === "REAL")      return "text-green-400"
  if (verdict === "UNCERTAIN") return "text-yellow-400"
  return "text-gray-400"
}

export const getVerdictBg = (verdict: Verdict): string => {
  if (verdict === "FAKE")      return "bg-red-500/20 border-red-500/50"
  if (verdict === "REAL")      return "bg-green-500/20 border-green-500/50"
  if (verdict === "UNCERTAIN") return "bg-yellow-500/20 border-yellow-500/50"
  return "bg-gray-500/20 border-gray-500/50"
}

export const getVerdictEmoji = (verdict: Verdict): string => {
  if (verdict === "FAKE")      return "🔴"
  if (verdict === "REAL")      return "🟢"
  if (verdict === "UNCERTAIN") return "🟡"
  return "⚪"
}

export const getVerificationColor = (verdict: VerificationVerdict): string => {
  if (verdict === "CONFIRMED_FAKE") return "text-red-400"
  if (verdict === "LIKELY_FAKE")    return "text-orange-400"
  if (verdict === "UNVERIFIED")     return "text-yellow-400"
  if (verdict === "LIKELY_REAL")    return "text-lime-400"
  if (verdict === "CONFIRMED_REAL") return "text-green-400"
  return "text-gray-400"
}

export const getVerificationBg = (verdict: VerificationVerdict): string => {
  if (verdict === "CONFIRMED_FAKE") return "bg-red-500/20 border-red-500/50"
  if (verdict === "LIKELY_FAKE")    return "bg-orange-500/20 border-orange-500/50"
  if (verdict === "UNVERIFIED")     return "bg-yellow-500/20 border-yellow-500/50"
  if (verdict === "LIKELY_REAL")    return "bg-lime-500/20 border-lime-500/50"
  if (verdict === "CONFIRMED_REAL") return "bg-green-500/20 border-green-500/50"
  return "bg-gray-500/20 border-gray-500/50"
}

export const getScoreColor = (score: number): string => {
  if (score >= 75) return "#22c55e"
  if (score >= 50) return "#eab308"
  if (score >= 25) return "#f97316"
  return "#ef4444"
}

export const formatDate = (dateString: string): string => {
  if (!dateString) return ""
  return new Date(dateString).toLocaleDateString("en-IN", {
    day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  })
}

export const truncateText = (text: string, maxLength: number): string => {
  if (!text) return ""
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength) + "..."
}
