/**
 * background.js — Service Worker
 *
 * Responsibilities:
 *  - Capture tab audio via chrome.tabCapture (requires service worker context)
 *  - Relay the MediaStream ID back to the popup so it can attach to the stream
 *  - Handle extension lifecycle messages
 */

// Map tabId → capture stream (kept alive while recording)
const activeCaptures = {};

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  switch (msg.type) {

    // ── Start tab audio capture ──────────────────────────────────────────────
    case "START_TAB_CAPTURE": {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        if (!tabs || tabs.length === 0) {
          sendResponse({ error: "No active tab found" });
          return;
        }

        const tabId = tabs[0].id;

        // chrome.tabCapture.capture must be called from the service worker
        chrome.tabCapture.capture(
          { audio: true, video: false },
          (stream) => {
            if (chrome.runtime.lastError || !stream) {
              sendResponse({
                error: chrome.runtime.lastError?.message || "Tab capture failed",
              });
              return;
            }

            // Keep a reference so the stream stays alive
            activeCaptures[tabId] = stream;

            // We can't pass a MediaStream across message boundaries directly.
            // Instead we store it and let the popup retrieve it via getTabStream.
            sendResponse({ success: true, tabId });
          }
        );
      });

      // Return true to keep the message channel open for the async response
      return true;
    }

    // ── Stop tab audio capture ───────────────────────────────────────────────
    case "STOP_TAB_CAPTURE": {
      const { tabId } = msg;
      if (activeCaptures[tabId]) {
        activeCaptures[tabId].getTracks().forEach((t) => t.stop());
        delete activeCaptures[tabId];
      }
      sendResponse({ success: true });
      return true;
    }

    // ── Retrieve the captured stream for a tab ───────────────────────────────
    // NOTE: MediaStream objects cannot cross the service-worker boundary via
    // sendMessage. The popup must use chrome.tabCapture.capture() directly
    // (which works in MV3 from the popup context too). This message is kept
    // for future use / debugging.
    case "GET_CAPTURE_STATUS": {
      const { tabId } = msg;
      sendResponse({ active: !!activeCaptures[tabId] });
      return true;
    }

    // ── Detect meeting platform on the active tab ────────────────────────────
    case "DETECT_PLATFORM": {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        if (!tabs || tabs.length === 0) {
          sendResponse({ platform: "unknown", url: "" });
          return;
        }
        const url = tabs[0].url || "";
        let platform = "web";
        if (url.includes("meet.google.com"))   platform = "google_meet";
        else if (url.includes("zoom.us"))       platform = "zoom";
        else if (url.includes("teams.microsoft.com")) platform = "teams";
        else if (url.includes("webex.com"))     platform = "webex";
        sendResponse({ platform, url, tabId: tabs[0].id });
      });
      return true;
    }

    default:
      break;
  }
});
