/**
 * Service Worker — runs in background
 * Handles extension installation and updates
 */

chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason === 'install') {
    console.log('FakeGuard installed!')

    // Set default storage values
    chrome.storage.local.set({
      apiUrl:          'http://localhost:8000',
      highlightEnabled: true,
    })

    // Open FakeGuard website on first install
    chrome.tabs.create({ url: 'http://localhost:3000' })
  }

  if (details.reason === 'update') {
    console.log('FakeGuard updated to', chrome.runtime.getManifest().version)
  }
})

// Handle extension icon click (optional shortcut)
chrome.action.onClicked.addListener((tab) => {
  // Popup handles this, but we can add keyboard shortcut logic here
  console.log('FakeGuard clicked on:', tab.url)
})