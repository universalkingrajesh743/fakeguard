import axios from "axios"
import { DetectionResult, VerificationResult, DetectionRequest, VerifyRequest } from "./types"

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"

const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token")
    if (token) config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      try {
        const refresh = localStorage.getItem("refresh_token")
        if (refresh) {
          const res = await axios.post(`${BASE_URL}/auth/token/refresh/`, { refresh })
          localStorage.setItem("access_token", res.data.access)
          original.headers.Authorization = `Bearer ${res.data.access}`
          return api(original)
        }
      } catch {
        localStorage.removeItem("access_token")
        localStorage.removeItem("refresh_token")
        window.location.href = "/login"
      }
    }
    return Promise.reject(error)
  }
)

export const detectNews = async (data: DetectionRequest): Promise<DetectionResult> => {
  const res = await api.post("/detect/analyze/", data)
  return res.data
}

export const getDetection = async (id: number): Promise<DetectionResult> => {
  const res = await api.get(`/detect/result/${id}/`)
  return res.data
}

export const getDetectionHistory = async (): Promise<DetectionResult[]> => {
  const res = await api.get("/detect/history/")
  return res.data.results || res.data
}

export const getRecentDetections = async (): Promise<DetectionResult[]> => {
  const res = await api.get("/detect/recent/")
  return res.data.results || res.data
}

export const getModelStatus = async () => {
  const res = await api.get("/detect/status/")
  return res.data
}

export const verifyNews = async (data: VerifyRequest): Promise<VerificationResult> => {
  const res = await api.post("/verify/check/", data)
  return res.data
}

export const getVerification = async (detectionId: number): Promise<VerificationResult> => {
  const res = await api.get(`/verify/result/${detectionId}/`)
  return res.data
}

export const login = async (data: { email: string; password: string }) => {
  const res = await api.post("/auth/login/", data)
  return res.data
}

export const register = async (data: { email: string; username: string; password: string; full_name?: string }) => {
  const res = await api.post("/auth/register/", data)
  return res.data
}

export const getProfile = async () => {
  const res = await api.get("/auth/profile/")
  return res.data
}

export default api

// ══════════════════════════════════════════════
// ANALYTICS API FUNCTIONS
// ══════════════════════════════════════════════
export const getGlobalStats = async () => {
  const res = await api.get("/analytics/global/")
  return res.data
}

export const getDailyTrends = async (days = 30) => {
  const res = await api.get(`/analytics/trends/daily/?days=${days}`)
  return res.data
}

export const getTrendingTopics = async (limit = 10) => {
  const res = await api.get(`/analytics/trending/?limit=${limit}`)
  return res.data
}

export const getSourceStats = async (limit = 10) => {
  const res = await api.get(`/analytics/sources/?limit=${limit}`)
  return res.data
}

export const getVerdictDistribution = async () => {
  const res = await api.get("/analytics/distribution/")
  return res.data
}

export const getUserAnalytics = async () => {
  const res = await api.get("/analytics/user/")
  return res.data
}

export const explainDetection = async (detectionId: number) => {
  const res = await api.post("/detect/explain/", { detection_id: detectionId })
  return res.data
}
