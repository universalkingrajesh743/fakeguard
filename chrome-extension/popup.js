// ── Constants ─────────────────────────────────────────────────
const DEFAULT_API = 'http://localhost:8000'

// ── DOM Elements ──────────────────────────────────────────────
const analyzeBtn      = document.getElementById('analyzeBtn')
const resultCard      = document.getElementById('resultCard')
const resultEmoji     = document.getElementById('resultEmoji')
const resultVerdict   = document.getElementById('resultVerdict')
const confidenceValue = document.getElementById('confidenceValue')
const confidenceBar   = document.getElementById('confidenceBar')
const credibilityScore= document.getElementById('credibilityScore')
const processingTime  = document.getElementById('processingTime')
const errorBox        = document.getElementById('errorBox')
const statusText      = document.getElementById('statusText')
const pageUrl         = document.getElementById('pageUrl')
const pageTitle       = document.getElementById('pageTitle')
const actionRow       = document.getElementById('actionRow')
const viewFullBtn     = document.getElementById('viewFullBtn')
const verifyBtn       = document.getElementById('verifyBtn')
const apiUrlInput     = document.getElementById('apiUrl')
const saveUrlBtn      = document.getElementById('saveUrl')
const highlightToggle = document.getElementById('highlightToggle')

let currentApiUrl     = DEFAULT_API
let currentTab        = null
let lastDetectionId   = null
let highlightEnabled  = false

// ── Initialize ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  // Load saved settings
  const saved = await chrome.storage.local.get(['apiUrl', 'highlightEnabled'])
  if (saved.apiUrl) {
    currentApiUrl       = saved.apiUrl
    apiUrlInput.value   = saved.apiUrl
  }
  if (saved.highlightEnabled) {
    highlightEnabled = saved.highlightEnabled
    if (highlightEnabled) highlightToggle.classList.add('active')
  }

  // Get current tab info
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
  currentTab = tab

  if (tab) {
    pageUrl.textContent   = tab.url || 'Unknown URL'
    pageTitle.textContent = tab.title || 'Unknown page'
  }
})

// ── Save API URL ──────────────────────────────────────────────
saveUrlBtn.addEventListener('click', async () => {
  const url = apiUrlInput.value.trim().replace(/\/$/, '')
  if (!url) return

  currentApiUrl = url
  await chrome.storage.local.set({ apiUrl: url })
  saveUrlBtn.textContent = 'Saved!'
  saveUrlBtn.style.color = '#22c55e'
  setTimeout(() => {
    saveUrlBtn.textContent = 'Save'
    saveUrlBtn.style.color = ''
  }, 1500)
})

// ── Toggle Highlight ──────────────────────────────────────────
highlightToggle.addEventListener('click', async () => {
  highlightEnabled = !highlightEnabled
  highlightToggle.classList.toggle('active', highlightEnabled)
  await chrome.storage.local.set({ highlightEnabled })
})

// ── Main Analyze Button ───────────────────────────────────────
analyzeBtn.addEventListener('click', async () => {
  if (!currentTab) return

  // Reset UI
  hideResult()
  hideError()
  setLoading(true)
  setStatus('Extracting page content...')

  try {
    // Step 1: Extract text from current page
    const [extraction] = await chrome.scripting.executeScript({
      target: { tabId: currentTab.id },
      func:   extractPageContent,
    })

    if (!extraction?.result) {
      throw new Error('Could not extract page content')
    }

    const { text, title, url } = extraction.result

    if (!text || text.length < 50) {
      throw new Error('Not enough text on this page to analyze')
    }

    setStatus(`Analyzing ${text.length} characters...`)

    // Step 2: Call FakeGuard API
    const token    = await getStoredToken()
    const headers  = { 'Content-Type': 'application/json' }
    if (token) headers['Authorization'] = `Bearer ${token}`

    const response = await fetch(`${currentApiUrl}/api/v1/detect/analyze/`, {
      method:  'POST',
      headers: headers,
      body:    JSON.stringify({
        text:      text.slice(0, 10000), // Limit text size
        title:     title,
        url:       url,
        is_public: false,
      }),
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      throw new Error(errData.error || `API error: ${response.status}`)
    }

    const data = await response.json()
    lastDetectionId = data.id

    // Step 3: Show result
    setLoading(false)
    setStatus('')
    showResult(data)

    // Step 4: Highlight suspicious text if enabled
    if (highlightEnabled && data.verdict === 'FAKE') {
      highlightSuspiciousText(data)
    }

  } catch (err) {
    setLoading(false)
    setStatus('')
    showError(err.message || 'Analysis failed. Is FakeGuard backend running?')
  }
})

// ── Extract Page Content (runs in page context) ───────────────
function extractPageContent() {
  /**
   * This function runs INSIDE the webpage.
   * Extracts article text, title, and URL.
   */

  // Remove unwanted elements
  const unwanted = ['script', 'style', 'nav', 'footer', 'header',
                     'aside', 'advertisement', '.ads', '#ads']
  const clone = document.cloneNode(true)

  // Try to find article content
  const articleSelectors = [
    'article',
    '[role="main"]',
    '.article-body',
    '.post-content',
    '.entry-content',
    '.article-content',
    '#article-body',
    'main',
  ]

  let mainContent = null
  for (const sel of articleSelectors) {
    const el = document.querySelector(sel)
    if (el && el.textContent.length > 200) {
      mainContent = el
      break
    }
  }

  // Get text from best source
  let text = ''
  if (mainContent) {
    text = mainContent.innerText
  } else {
    // Fallback: get all paragraph text
    const paragraphs = document.querySelectorAll('p')
    text = Array.from(paragraphs)
      .map(p => p.innerText.trim())
      .filter(t => t.length > 30)
      .join(' ')
  }

  // Get page meta description as fallback
  const metaDesc = document.querySelector('meta[name="description"]')
  const description = metaDesc ? metaDesc.content : ''

  // Clean up text
  text = text.replace(/\s+/g, ' ').trim()

  return {
    text:  text || description,
    title: document.title || '',
    url:   window.location.href,
  }
}

// ── Highlight Suspicious Text ─────────────────────────────────
async function highlightSuspiciousText(data) {
  if (!currentTab || !lastDetectionId) return

  try {
    await chrome.scripting.executeScript({
      target: { tabId: currentTab.id },
      func:   (verdict) => {
        // Add visual indicator on the page
        const banner = document.createElement('div')
        banner.style.cssText = `
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          z-index: 999999;
          background: linear-gradient(135deg, #ef4444, #dc2626);
          color: white;
          padding: 10px 20px;
          text-align: center;
          font-family: system-ui, sans-serif;
          font-size: 14px;
          font-weight: 600;
          box-shadow: 0 2px 10px rgba(0,0,0,0.3);
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 10px;
        `
        banner.innerHTML = `
          <span>⚠️</span>
          <span>FakeGuard Alert: This page may contain fake news!</span>
          <button onclick="this.parentElement.remove()" style="
            background: rgba(255,255,255,0.2);
            border: none;
            color: white;
            border-radius: 4px;
            padding: 2px 8px;
            cursor: pointer;
            font-size: 12px;
            margin-left: 10px;
          ">✕ Dismiss</button>
        `
        document.body.prepend(banner)
      },
      args: [data.verdict],
    })
  } catch (err) {
    console.log('Could not inject highlight:', err)
  }
}

// ── Show/Hide Result ──────────────────────────────────────────
function showResult(data) {
  const verdict   = data.verdict
  const confidence= (data.confidence * 100).toFixed(1)
  const score     = data.credibility_score
  const timeMs    = data.processing_time_ms

  // Emoji and color
  const emojiMap   = { FAKE: '🔴', REAL: '🟢', UNCERTAIN: '🟡' }
  const colorMap   = { FAKE: '#f87171', REAL: '#4ade80', UNCERTAIN: '#facc15' }
  const barColorMap= {
    FAKE:      'linear-gradient(90deg, #ef4444, #f97316)',
    REAL:      'linear-gradient(90deg, #22c55e, #16a34a)',
    UNCERTAIN: 'linear-gradient(90deg, #eab308, #ca8a04)',
  }
  const scoreColorMap = {
    FAKE: '#f87171', REAL: '#4ade80', UNCERTAIN: '#facc15'
  }

  // Update UI
  resultCard.className = `result-card ${verdict.toLowerCase()}`
  resultCard.style.display = 'block'

  resultEmoji.textContent = emojiMap[verdict] || '⚪'

  resultVerdict.textContent = verdict
  resultVerdict.className   = `result-verdict ${verdict.toLowerCase()}`

  confidenceValue.textContent = `${confidence}%`
  confidenceValue.style.color = colorMap[verdict]

  confidenceBar.style.width      = `${confidence}%`
  confidenceBar.style.background = barColorMap[verdict]

  const scoreColor = score >= 70 ? '#4ade80' : score >= 40 ? '#facc15' : '#f87171'
  credibilityScore.textContent   = `${score}/100`
  credibilityScore.style.color   = scoreColor

  processingTime.textContent = `${timeMs}ms`

  // Show action buttons
  actionRow.style.display = 'flex'

  if (lastDetectionId) {
    viewFullBtn.href = `http://localhost:3000/result/${lastDetectionId}`
    verifyBtn.href   = `http://localhost:3000/result/${lastDetectionId}?verify=true`
    viewFullBtn.target = '_blank'
    verifyBtn.target   = '_blank'
  }
}

function hideResult() {
  resultCard.style.display = 'none'
  actionRow.style.display  = 'none'
}

function showError(message) {
  errorBox.textContent    = `⚠️ ${message}`
  errorBox.style.display  = 'block'
}

function hideError() {
  errorBox.style.display = 'none'
}

// ── Loading State ─────────────────────────────────────────────
function setLoading(loading) {
  analyzeBtn.disabled = loading
  analyzeBtn.innerHTML = loading
    ? '<div class="spinner"></div><span>Analyzing...</span>'
    : '<span>🔍</span><span>Analyze This Page</span>'
}

function setStatus(text) {
  statusText.textContent = text
}

// ── Get Auth Token ────────────────────────────────────────────
async function getStoredToken() {
  try {
    const result = await chrome.storage.local.get(['access_token'])
    return result.access_token || null
  } catch {
    return null
  }
}