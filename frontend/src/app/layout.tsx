import type { Metadata } from "next"
import { Inter } from "next/font/google"
import "./globals.css"
import Navbar from "@/components/Navbar"
import { Toaster } from "react-hot-toast"

const inter = Inter({ subsets: ["latin"] })

export const metadata: Metadata = {
  title: "FakeGuard — AI Fake News Detection",
  description: "Detect fake news with AI and multi-source verification",
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="fixed inset-0 bg-grid pointer-events-none" />
        <div className="fixed top-0 left-1/2 -translate-x-1/2 w-96 h-64 bg-purple-600/10 blur-3xl pointer-events-none" />
        <div className="relative z-10">
          <Navbar />
          <main className="min-h-screen">{children}</main>
          <footer className="border-t border-white/5 py-8 mt-16">
            <div className="max-w-7xl mx-auto px-4 text-center">
              <p className="text-gray-500 text-sm">FakeGuard — AI-powered fake news detection</p>
            </div>
          </footer>
        </div>
        <Toaster position="top-right"
          toastOptions={{ style: { background: "#16161e", color: "#e8e8f0", border: "1px solid #2a2a3a" } }} />
      </body>
    </html>
  )
}
