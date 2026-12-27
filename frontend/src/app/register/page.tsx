"use client"
import React, { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import toast from "react-hot-toast"
import { FiShield, FiMail, FiLock, FiUser, FiEye, FiEyeOff } from "react-icons/fi"
import { register } from "@/lib/api"

export default function RegisterPage() {
  const router = useRouter()

  const [email,     setEmail]     = useState("")
  const [username,  setUsername]  = useState("")
  const [fullName,  setFullName]  = useState("")
  const [password,  setPassword]  = useState("")
  const [password2, setPassword2] = useState("")
  const [showPass,  setShowPass]  = useState(false)
  const [loading,   setLoading]   = useState(false)
  const [errors,    setErrors]    = useState<Record<string, string>>({})

  const validate = () => {
    const e: Record<string, string> = {}
    if (!email)              e.email     = "Email is required"
    if (!username)           e.username  = "Username is required"
    if (username.length < 3) e.username  = "Username must be at least 3 characters"
    if (!password)           e.password  = "Password is required"
    if (password.length < 8) e.password  = "Password must be at least 8 characters"
    if (password !== password2) e.password2 = "Passwords do not match"
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!validate()) return
    setLoading(true)
    try {
      const res = await register({
        email,
        username,
        full_name: fullName,
        password,
        password2,
      })
      localStorage.setItem("access_token",  res.tokens.access)
      localStorage.setItem("refresh_token", res.tokens.refresh)
      toast.success("Account created! Welcome to FakeGuard!")
      router.push("/dashboard")
    } catch (err: any) {
      const data = err?.response?.data
      if (data?.details) {
        const fieldErrors: Record<string, string> = {}
        Object.entries(data.details).forEach(([key, val]) => {
          fieldErrors[key] = Array.isArray(val) ? (val[0] as string) : (val as string)
        })
        setErrors(fieldErrors)
      }
      toast.error(data?.error || "Registration failed")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">

        <div className="text-center mb-8">
          <div className="w-14 h-14 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <FiShield className="text-white text-2xl" />
          </div>
          <h1 className="text-3xl font-black text-white">Create Account</h1>
          <p className="text-gray-400 mt-2">Join FakeGuard and fight misinformation</p>
        </div>

        <div className="glass-card p-8">
          <form onSubmit={handleSubmit} className="space-y-4">

            {/* Full Name */}
            <div>
              <label className="text-sm text-gray-400 mb-2 block">
                Full Name (optional)
              </label>
              <div className="relative">
                <FiUser className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={16} />
                <input
                  type="text"
                  placeholder="John Doe"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="input-dark pl-10"
                />
              </div>
            </div>

            {/* Email */}
            <div>
              <label className="text-sm text-gray-400 mb-2 block">
                Email Address
              </label>
              <div className="relative">
                <FiMail className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={16} />
                <input
                  type="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className={`input-dark pl-10 ${errors.email ? "border-red-500/50" : ""}`}
                />
              </div>
              {errors.email && (
                <p className="text-red-400 text-xs mt-1">{errors.email}</p>
              )}
            </div>

            {/* Username */}
            <div>
              <label className="text-sm text-gray-400 mb-2 block">
                Username
              </label>
              <div className="relative">
                <FiUser className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={16} />
                <input
                  type="text"
                  placeholder="john123"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className={`input-dark pl-10 ${errors.username ? "border-red-500/50" : ""}`}
                />
              </div>
              {errors.username && (
                <p className="text-red-400 text-xs mt-1">{errors.username}</p>
              )}
            </div>

            {/* Password */}
            <div>
              <label className="text-sm text-gray-400 mb-2 block">
                Password
              </label>
              <div className="relative">
                <FiLock className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={16} />
                <input
                  type={showPass ? "text" : "password"}
                  placeholder="Min 8 characters"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className={`input-dark pl-10 pr-10 ${errors.password ? "border-red-500/50" : ""}`}
                />
                <button
                  type="button"
                  onClick={() => setShowPass(!showPass)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                >
                  {showPass ? <FiEyeOff size={16} /> : <FiEye size={16} />}
                </button>
              </div>
              {errors.password && (
                <p className="text-red-400 text-xs mt-1">{errors.password}</p>
              )}
            </div>

            {/* Confirm Password */}
            <div>
              <label className="text-sm text-gray-400 mb-2 block">
                Confirm Password
              </label>
              <div className="relative">
                <FiLock className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={16} />
                <input
                  type={showPass ? "text" : "password"}
                  placeholder="Repeat your password"
                  value={password2}
                  onChange={(e) => setPassword2(e.target.value)}
                  className={`input-dark pl-10 ${errors.password2 ? "border-red-500/50" : ""}`}
                />
              </div>
              {errors.password2 && (
                <p className="text-red-400 text-xs mt-1">{errors.password2}</p>
              )}
            </div>

            {/* Benefits Box */}
            <div className="glass-card p-3 border border-white/5">
              <p className="text-xs text-gray-500 mb-2">By creating an account you get:</p>
              <div className="grid grid-cols-2 gap-1">
                {[
                  "Check history",
                  "Credibility score",
                  "Save articles",
                  "Email alerts",
                ].map((f) => (
                  <div key={f} className="flex items-center gap-1 text-xs text-gray-400">
                    <span className="text-green-400">✓</span>
                    {f}
                  </div>
                ))}
              </div>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full py-3.5 text-base"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin inline-block" />
                  Creating Account...
                </span>
              ) : (
                "Create Free Account"
              )}
            </button>

          </form>

          <div className="mt-6 text-center">
            <p className="text-gray-500 text-sm">
              Already have an account?{" "}
              <Link
                href="/login"
                className="text-indigo-400 hover:text-indigo-300 font-medium"
              >
                Login here
              </Link>
            </p>
          </div>
        </div>

      </div>
    </div>
  )
}
