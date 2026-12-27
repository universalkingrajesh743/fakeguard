/**
 * Content Script — runs on every webpage
 * Listens for messages from popup.js
 * Can modify page DOM if needed
 */

// Listen for messages from popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'GET_PAGE_CONTENT') {
    const content = extractContent()
    sendResponse(content)
  }

  if (message.type === 'HIGHLIGHT_FAKE') {
    addFakeBanner(message.verdict)
    sendResponse({ success: true })
  }

  return true // Keep message channel open for async
})

function extractContent() {
  const articleEl = (
    document.querySelector('article') ||
    document.querySelector('[role="main"]') ||
    document.querySelector('.article-body') ||
    document.querySelector('.post-content') ||
    document.querySelector('main')
  )

  let text = ''
  if (articleEl) {
    text = articleEl.innerText
  } else {
    const paragraphs = document.querySelectorAll('p')
    text = Array.from(paragraphs)
      .map(p => p.innerText.trim())
      .filter(t => t.length > 30)
      .join(' ')
  }

  return {
    text:  text.replace(/\s+/g, ' ').trim(),
    title: document.title,
    url:   window.location.href,
  }
}

function addFakeBanner(verdict) {
  if (document.getElementById('fakeguard-banner')) return

  const banner = document.createElement('div')
  banner.id    = 'fakeguard-banner'
  banner.style.cssText = `
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    right: 0 !important;
    z-index: 2147483647 !important;
    background: linear-gradient(135deg, #ef4444, #dc2626) !important;
    color: white !important;
    padding: 12px 20px !important;
    text-align: center !important;
    font-family: system-ui, sans-serif !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 20px rgba(239, 68, 68, 0.5) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 12px !important;
  `
  banner.innerHTML = `
    <span style="font-size:18px">⚠️</span>
    <span>FakeGuard: This page may contain FAKE NEWS!</span>
    <button onclick="document.getElementById('fakeguard-banner').remove()" 
      style="background:rgba(255,255,255,0.25);border:none;color:white;
             border-radius:6px;padding:4px 10px;cursor:pointer;font-size:12px">
      Dismiss
    </button>
  `
  document.body.insertBefore(banner, document.body.firstChild)

  // Push page content down so banner doesn't cover it
  document.body.style.marginTop = '48px'
}