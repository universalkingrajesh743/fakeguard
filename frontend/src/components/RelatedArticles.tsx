import React from "react"
import { RelatedArticle } from "@/lib/types"
import { FiExternalLink, FiShield } from "react-icons/fi"

export default function RelatedArticles({ articles }: { articles: RelatedArticle[] }) {
  if (!articles || articles.length === 0) return null
  return (
    <div className="glass-card p-6">
      <h4 className="text-white font-semibold mb-4">
        Related Real News Found
        <span className="text-xs text-gray-500 font-normal ml-2">({articles.length} articles)</span>
      </h4>
      <div className="space-y-3">
        {articles.map((article, i) => (
          <a key={i} href={article.url} target="_blank" rel="noopener noreferrer"
            className="flex items-start gap-3 p-3 rounded-xl bg-white/5 hover:bg-white/10 transition-all group">
            <div className="flex-1 min-w-0">
              <p className="text-sm text-white font-medium group-hover:text-indigo-400 transition-colors line-clamp-2">
                {article.title}
              </p>
              <div className="flex items-center gap-2 mt-1">
                <span className="text-xs text-gray-500">{article.source}</span>
                {article.is_trusted && (
                  <span className="flex items-center gap-1 text-xs text-green-400">
                    <FiShield size={10} />Trusted
                  </span>
                )}
              </div>
            </div>
            <FiExternalLink size={14} className="text-gray-600 group-hover:text-indigo-400 flex-shrink-0 mt-1" />
          </a>
        ))}
      </div>
    </div>
  )
}
