"use client"
import React, { createContext, useContext, useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { login as apiLogin, register as apiRegister, getProfile } from "@/lib/api"

interface User {
  id: number
  email: string
  username: string
  full_name: string
  credibility_score: number
  credibility_level: string
  total_checks: number
}

interface AuthContextType {
  user: User | null
  isLoading: boolean
  isLoggedIn: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: RegisterData) => Promise<void>
  logout: () => void
}

interface RegisterData {
  email: string
  username: string
  password: string
  password2: string
  full_name?: string
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user,      setUser]      = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const router = useRouter()

  useEffect(() => {
    const token = localStorage.getItem("access_token")
    if (token) {
      getProfile()
        .then(setUser)
        .catch(() => {
          localStorage.removeItem("access_token")
          localStorage.removeItem("refresh_token")
        })
        .finally(() => setIsLoading(false))
    } else {
      setIsLoading(false)
    }
  }, [])

  const login = async (email: string, password: string) => {
    const res = await apiLogin({ email, password })
    localStorage.setItem("access_token",  res.tokens.access)
    localStorage.setItem("refresh_token", res.tokens.refresh)
    setUser(res.user)
  }

  const register = async (data: RegisterData) => {
    const res = await apiRegister(data)
    localStorage.setItem("access_token",  res.tokens.access)
    localStorage.setItem("refresh_token", res.tokens.refresh)
    setUser(res.user)
  }

  const logout = () => {
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    setUser(null)
    router.push("/")
  }

  return (
    <AuthContext.Provider value={{
      user, isLoading,
      isLoggedIn: !!user,
      login, register, logout,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error("useAuth must be used inside AuthProvider")
  return context
}
