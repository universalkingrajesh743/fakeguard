"use client"
import React, { useState, useEffect } from "react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { FiShield, FiMenu, FiX, FiUser, FiLogOut } from "react-icons/fi"
import { getProfile } from "@/lib/api"

export default function Navbar() {
  const pathname  = usePathname()
  const router    = useRouter()
  const [open,    setOpen]    = useState(false)
  const [user,    setUser]    = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem("access_token")
    if (token) {
      getProfile()
        .then(setUser)
        .catch(() => setUser(null))
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [pathname])

  const handleLogout = () => {
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    setUser(null)
    router.push("/")
  }

  const links = [
  { href: "/",           label: "Detect"    },
  { href: "/whatsapp",   label: "WhatsApp"  },
  { href: "/analytics",  label: "Analytics" },
  { href: "/dashboard",  label: "Dashboard" },
]

  return (
    <nav className="sticky top-0 z-50 border-b border-white/5 bg-[#0a0a0f]/80 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">

        <Link href="/" className="flex items-center gap-2">
          <div className="w-8 h-8 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center">
            <FiShield className="text-white text-sm" />
          </div>
          <span className="font-bold text-lg gradient-text">FakeGuard</span>
        </Link>

        <div className="hidden md:flex items-center gap-1">
          {links.map((link) => (
            <Link key={link.href} href={link.href}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                pathname === link.href
                  ? "bg-indigo-500/20 text-indigo-400"
                  : "text-gray-400 hover:text-white hover:bg-white/5"
              }`}>
              {link.label}
            </Link>
          ))}
        </div>

        <div className="hidden md:flex items-center gap-3">
          {!loading && (
            user ? (
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2 bg-white/5 rounded-xl px-3 py-2">
                  <div className="w-7 h-7 bg-indigo-500 rounded-full flex items-center justify-center">
                    <FiUser size={12} className="text-white" />
                  </div>
                  <div>
                    <p className="text-white text-xs font-semibold">{user.username}</p>
                    <p className="text-gray-500 text-xs">{user.credibility_score}/100 credibility</p>
                  </div>
                </div>
                <button onClick={handleLogout}
                  className="flex items-center gap-1 text-sm text-gray-400 hover:text-red-400 transition-colors px-3 py-2">
                  <FiLogOut size={14} />Logout
                </button>
              </div>
            ) : (
              <>
                <Link href="/login"    className="text-sm text-gray-400 hover:text-white px-4 py-2">Login</Link>
                <Link href="/register" className="btn-primary text-sm px-4 py-2">Sign Up Free</Link>
              </>
            )
          )}
        </div>

        <button className="md:hidden text-gray-400" onClick={() => setOpen(!open)}>
          {open ? <FiX size={20} /> : <FiMenu size={20} />}
        </button>
      </div>

      {open && (
        <div className="md:hidden border-t border-white/5 bg-[#0a0a0f] px-4 py-4 space-y-2">
          {links.map((link) => (
            <Link key={link.href} href={link.href} onClick={() => setOpen(false)}
              className="block px-4 py-2 rounded-lg text-gray-400 hover:text-white hover:bg-white/5 text-sm">
              {link.label}
            </Link>
          ))}
          <div className="flex gap-3 pt-2">
            {user ? (
              <button onClick={handleLogout}
                className="w-full text-center py-2 text-sm text-red-400 border border-red-500/30 rounded-lg">
                Logout
              </button>
            ) : (
              <>
                <Link href="/login"    className="flex-1 text-center py-2 text-sm text-gray-400 border border-white/10 rounded-lg">Login</Link>
                <Link href="/register" className="flex-1 text-center py-2 text-sm btn-primary">Sign Up</Link>
              </>
            )}
          </div>
        </div>
      )}
    </nav>
  )
}
