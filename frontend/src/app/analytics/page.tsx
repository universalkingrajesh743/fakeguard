"use client"
import React, { useEffect, useState } from "react"
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie,
  Cell, BarChart, Bar, Legend,
} from "recharts"
import {
  getGlobalStats, getDailyTrends,
  getTrendingTopics, getSourceStats,
  getVerdictDistribution,
} from "@/lib/api"
import { FiTrendingUp, FiShield, FiAlertCircle, FiActivity } from "react-icons/fi"

const PIE_COLORS = ["#ef4444", "#22c55e", "#eab308"]

function StatCard({ icon, label, value, sub, color }: {
  icon: React.ReactNode
  label: string
  value: string | number
  sub?: string
  color: string
}) {
  return (
    <div className="glass-card p-6 border border-white/5">
      <div className="flex items-start justify-between mb-4">
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color}`}>
          {icon}
        </div>
      </div>
      <div className="text-3xl font-black text-white mb-1">{value}</div>
      <div className="text-gray-400 text-sm">{label}</div>
      {sub && <div className="text-xs text-gray-600 mt-1">{sub}</div>}
    </div>
  )
}

export default function AnalyticsPage() {
  const [globalStats,   setGlobalStats]   = useState<any>(null)
  const [dailyTrends,   setDailyTrends]   = useState<any[]>([])
  const [trending,      setTrending]      = useState<any[]>([])
  const [sources,       setSources]       = useState<any[]>([])
  const [distribution,  setDistribution]  = useState<any>(null)
  const [loading,       setLoading]       = useState(true)
  const [days,          setDays]          = useState(14)

  useEffect(() => {
    const load = async () => {
      setLoading(true)
      try {
        const [g, t, tr, s, d] = await Promise.all([
          getGlobalStats(),
          getDailyTrends(days),
          getTrendingTopics(8),
          getSourceStats(8),
          getVerdictDistribution(),
        ])
        setGlobalStats(g)
        setDailyTrends(t)
        setTrending(tr)
        setSources(s)
        setDistribution(d)
      } catch (e) {
        console.error("Analytics load error:", e)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [days])

  if (loading) return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="text-center">
        <div className="w-12 h-12 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mx-auto mb-4" />
        <p className="text-gray-400">Loading analytics...</p>
      </div>
    </div>
  )

  const pieData = distribution ? [
    { name: "Fake",      value: distribution.counts.FAKE },
    { name: "Real",      value: distribution.counts.REAL },
    { name: "Uncertain", value: distribution.counts.UNCERTAIN },
  ] : []

  return (
    <div className="max-w-7xl mx-auto px-4 py-12">

      <div className="mb-8">
        <h1 className="text-3xl font-black text-white mb-2">Analytics Dashboard</h1>
        <p className="text-gray-400">Platform-wide fake news detection statistics</p>
      </div>

      {/* ── Global Stats Row ─────────────────────────────── */}
      {globalStats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <StatCard
            icon={<FiActivity className="text-indigo-400" />}
            label="Total Checks"
            value={globalStats.total_checks.toLocaleString()}
            sub={`${globalStats.checks_today} today`}
            color="bg-indigo-500/20"
          />
          <StatCard
            icon={<FiAlertCircle className="text-red-400" />}
            label="Fake Detected"
            value={globalStats.total_fake.toLocaleString()}
            sub={`${globalStats.fake_percentage}% of all checks`}
            color="bg-red-500/20"
          />
          <StatCard
            icon={<FiShield className="text-green-400" />}
            label="Real Confirmed"
            value={globalStats.total_real.toLocaleString()}
            sub="Verified as real"
            color="bg-green-500/20"
          />
          <StatCard
            icon={<FiTrendingUp className="text-yellow-400" />}
            label="Avg Credibility"
            value={`${globalStats.avg_credibility}/100`}
            sub="Platform average"
            color="bg-yellow-500/20"
          />
        </div>
      )}

      {/* ── Charts Row ───────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">

        {/* Line Chart - Daily Trends */}
        <div className="lg:col-span-2 glass-card p-6 border border-white/5">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-white font-semibold">Detection Trends</h3>
            <div className="flex gap-2">
              {[7, 14, 30].map((d) => (
                <button key={d} onClick={() => setDays(d)}
                  className={`text-xs px-3 py-1 rounded-lg transition-all ${
                    days === d
                      ? "bg-indigo-600 text-white"
                      : "bg-white/5 text-gray-400 hover:bg-white/10"
                  }`}>
                  {d}d
                </button>
              ))}
            </div>
          </div>
          {dailyTrends.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={dailyTrends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="date"
                  tick={{ fill: "#6b7280", fontSize: 10 }}
                  tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fill: "#6b7280", fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    background: "#16161e", border: "1px solid #2a2a3a",
                    borderRadius: "8px", color: "#e8e8f0",
                  }}
                />
                <Legend />
                <Line type="monotone" dataKey="fake"      stroke="#ef4444" strokeWidth={2} dot={false} name="Fake" />
                <Line type="monotone" dataKey="real"      stroke="#22c55e" strokeWidth={2} dot={false} name="Real" />
                <Line type="monotone" dataKey="uncertain" stroke="#eab308" strokeWidth={2} dot={false} name="Uncertain" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-gray-500">
              <div className="text-center">
                <p className="text-4xl mb-2">📊</p>
                <p className="text-sm">No trend data yet</p>
                <p className="text-xs text-gray-600 mt-1">Check more articles to see trends</p>
              </div>
            </div>
          )}
        </div>

        {/* Pie Chart - Verdict Distribution */}
        <div className="glass-card p-6 border border-white/5">
          <h3 className="text-white font-semibold mb-6">Verdict Distribution</h3>
          {distribution && distribution.total > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%"
                    innerRadius={50} outerRadius={80}
                    paddingAngle={3} dataKey="value">
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "#16161e", border: "1px solid #2a2a3a",
                      borderRadius: "8px", color: "#e8e8f0",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-2 mt-4">
                {pieData.map((item, i) => (
                  <div key={i} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full" style={{ background: PIE_COLORS[i] }} />
                      <span className="text-gray-400">{item.name}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-white font-medium">{item.value}</span>
                      <span className="text-gray-600 text-xs">
                        ({distribution.percentages[item.name.toUpperCase()]}%)
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="h-[180px] flex items-center justify-center text-gray-500">
              <div className="text-center">
                <p className="text-4xl mb-2">🥧</p>
                <p className="text-sm">No data yet</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ── Bottom Row ───────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Trending Topics Bar Chart */}
        <div className="glass-card p-6 border border-white/5">
          <h3 className="text-white font-semibold mb-6">
            Trending Fake News Topics
          </h3>
          {trending.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart
                data={trending.slice(0, 6)}
                layout="vertical"
                margin={{ left: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis type="number" tick={{ fill: "#6b7280", fontSize: 10 }} />
                <YAxis type="category" dataKey="keyword"
                  tick={{ fill: "#9ca3af", fontSize: 11 }} width={80} />
                <Tooltip
                  contentStyle={{
                    background: "#16161e", border: "1px solid #2a2a3a",
                    borderRadius: "8px", color: "#e8e8f0",
                  }}
                />
                <Bar dataKey="fake_count" fill="#ef4444" radius={[0, 4, 4, 0]} name="Fake Articles" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[280px] flex items-center justify-center">
              <div className="text-center text-gray-500">
                <p className="text-4xl mb-2">📈</p>
                <p className="text-sm">No topics detected yet</p>
                <p className="text-xs text-gray-600 mt-1">
                  Topics appear after fake news is detected
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Source Credibility Table */}
        <div className="glass-card p-6 border border-white/5">
          <h3 className="text-white font-semibold mb-6">
            Source Credibility Ratings
          </h3>
          {sources.length > 0 ? (
            <div className="space-y-3">
              {sources.map((s, i) => (
                <div key={i} className="flex items-center gap-3">
                  <span className="text-gray-600 text-xs w-5">{i + 1}</span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-sm text-white font-medium truncate">
                        {s.domain}
                      </span>
                      <span className={`text-xs font-bold ml-2 flex-shrink-0 ${
                        s.reliability_label === "Reliable"   ? "text-green-400" :
                        s.reliability_label === "Mixed"      ? "text-yellow-400" :
                                                               "text-red-400"
                      }`}>
                        {s.avg_credibility}/100
                      </span>
                    </div>
                    <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-500"
                        style={{
                          width: `${s.avg_credibility}%`,
                          background:
                            s.avg_credibility >= 75 ? "#22c55e" :
                            s.avg_credibility >= 50 ? "#eab308" : "#ef4444",
                        }}
                      />
                    </div>
                    <div className="flex items-center justify-between mt-1">
                      <span className="text-xs text-gray-600">
                        {s.total_checks} checks
                      </span>
                      <span className={`text-xs ${
                        s.reliability_label === "Reliable"   ? "text-green-500" :
                        s.reliability_label === "Mixed"      ? "text-yellow-500" :
                                                               "text-red-500"
                      }`}>
                        {s.reliability_label}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="h-[280px] flex items-center justify-center">
              <div className="text-center text-gray-500">
                <p className="text-4xl mb-2">🌐</p>
                <p className="text-sm">No source data yet</p>
                <p className="text-xs text-gray-600 mt-1">
                  Submit URLs to see source ratings
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

    </div>
  )
}
