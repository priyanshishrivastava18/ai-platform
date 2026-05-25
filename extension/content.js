/**
 * content.js — injected into every page
 *
 * Responsibilities:
 *  - Detect which meeting platform is active
 *  - Show/hide a recording indicator banner
 *  - Relay page info back to popup / background
 */

(function () {
  "use strict";

  // ── Platform detection ─────────────────────────────────────────────────────
  const PLATFORMS = {
    "meet.google.com":        "Google Meet",
    "zoom.us":                "Zoom",
    "teams.microsoft.com":    "Microsoft Teams",
    "webex.com":              "Cisco Webex",
    "whereby.com":            "Whereby",
    "bluejeans.com":          "BlueJeans",
  };

  function detectPlatform() {
    const host = window.location.hostname;
    for (const [domain, name] of Object.entries(PLATFORMS)) {
      if (host.includes(domain)) return name;
    }
    return null;
  }

  const platform = detectPlatform();

  // ── Recording banner ───────────────────────────────────────────────────────
  let banner = null;

  function showBanner(meetingTitle) {
    if (banner) return;

    banner = document.createElement("div");
    banner.id = "ai-recorder-banner";
    banner.innerHTML = `
      <span class="ai-rec-dot"></span>
      <span class="ai-rec-label">AI Recording${meetingTitle ? `: ${meetingTitle}` : ""}</span>
    `;

    const style = document.createElement("style");
    style.textContent = `
      #ai-recorder-banner {
        position: fixed;
        top: 12px;
        right: 12px;
        z-index: 2147483647;
        display: flex;
        align-items: center;
        gap: 8px;
        background: rgba(20, 20, 20, 0.85);
        color: #fff;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        font-size: 13px;
        padding: 6px 14px;
        border-radius: 20px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.4);
        backdrop-filter: blur(6px);
        pointer-events: none;
        user-select: none;
      }
      .ai-rec-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: #f56565;
        animation: ai-pulse 1.4s ease-in-out infinite;
        flex-shrink: 0;
      }
      @keyframes ai-pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50%       { opacity: 0.5; transform: scale(0.85); }
      }
    `;

    document.head.appendChild(style);
    document.body.appendChild(banner);
  }

  function hideBanner() {
    if (banner) {
      banner.remove();
      banner = null;
    }
  }

  // ── Message listener ───────────────────────────────────────────────────────
  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    switch (msg.type) {
      case "getPageInfo":
        sendResponse({
          url:      window.location.href,
          title:    document.title,
          platform: platform || "web",
        });
        break;

      case "showRecordingBanner":
        showBanner(msg.meetingTitle || "");
        sendResponse({ ok: true });
        break;

      case "hideRecordingBanner":
        hideBanner();
        sendResponse({ ok: true });
        break;

      default:
        break;
    }
  });

  // Auto-announce platform to extension on load
  if (platform) {
    chrome.runtime.sendMessage({
      type:     "PLATFORM_DETECTED",
      platform: platform,
      url:      window.location.href,
    }).catch(() => {
      // Extension may not be listening yet — safe to ignore
    });
  }
})();
