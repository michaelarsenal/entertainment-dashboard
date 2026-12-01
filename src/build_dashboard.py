"""Build static entertainment dashboard HTML from data/reviews.json."""

from __future__ import annotations

import argparse
from datetime import date, timedelta
import json
from pathlib import Path

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Guardian Film &amp; TV Dashboard</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    :root {
      --background: #2b0b17;
      --card: rgba(48, 15, 30, 0.88);
      --border: #5e243a;
      --foreground: #fdf6f9;
      --muted-foreground: #d8b4c4;
      --primary: #e11d48;
      --primary-foreground: #ffffff;
      --secondary: #3f1426;
      --secondary-foreground: #fbeaf0;
      --warning: #fbbf24;
      --success: #34d399;
      --error: #f87171;
      --link: #fbbf24;
    }
    html.light {
      --background: #fdf6f2;
      --card: rgba(255, 255, 255, 0.92);
      --border: #e7d4cc;
      --foreground: #261018;
      --muted-foreground: #745562;
      --primary: #be123c;
      --primary-foreground: #ffffff;
      --secondary: #f6eae5;
      --secondary-foreground: #2b1821;
      --warning: #d97706;
      --success: #059669;
      --error: #dc2626;
      --link: #be123c;
    }
    body.cinema-bg {
      background-color: var(--background);
      background-image:
        radial-gradient(circle at 50% 0%, rgba(225, 29, 72, 0.28) 0%, rgba(76, 17, 37, 0.55) 45%, rgba(29, 7, 16, 0.95) 100%);
      background-attachment: fixed;
    }
    html.light body.cinema-bg {
      background-image:
        radial-gradient(circle at 50% 0%, rgba(251, 191, 36, 0.16) 0%, rgba(225, 29, 72, 0.08) 45%, rgba(253, 246, 242, 1) 100%);
    }
    .cinema-watermark {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 0;
      opacity: 0.055;
      background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220' viewBox='0 0 220 220'%3E%3Cg fill='none' stroke='%23fbbf24' stroke-width='2'%3E%3Ccircle cx='70' cy='70' r='34'/%3E%3Ccircle cx='70' cy='70' r='9'/%3E%3Ccircle cx='70' cy='49' r='6'/%3E%3Ccircle cx='70' cy='91' r='6'/%3E%3Ccircle cx='49' cy='70' r='6'/%3E%3Ccircle cx='91' cy='70' r='6'/%3E%3Crect x='130' y='125' width='68' height='50' rx='6'/%3E%3Cpath d='M130 140h68M144 125l10 15M164 125l10 15M184 125l10 15'/%3E%3C/g%3E%3C/svg%3E");
      background-repeat: repeat;
    }
    html.light .cinema-watermark {
      opacity: 0.07;
    }
    .line-clamp-2 {
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .star-filled { color: var(--warning); }
    .star-empty { color: var(--muted-foreground); opacity: 0.35; }
  </style>
</head>
<body class="cinema-bg text-[var(--foreground)] antialiased min-h-screen relative">
  <div class="cinema-watermark" aria-hidden="true"></div>
  <div class="h-1.5 w-full bg-gradient-to-r from-[#e11d48] via-[#fbbf24] to-[#9333ea] relative z-10"></div>
  <div class="max-w-7xl mx-auto space-y-5 p-4 md:p-6 relative z-10">

    <!-- Header -->
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-[var(--border)]">
      <div>
        <div class="flex flex-wrap items-center gap-2.5">
          <span class="text-xl" aria-hidden="true">🎬</span>
          <span id="mode-badge" class="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">
            __MODE_BADGE__
          </span>
          <h1 class="text-xl font-bold tracking-tight">Guardian Film &amp; TV Dashboard</h1>
        </div>
        <p class="text-xs text-[var(--muted-foreground)] mt-1">
          Last __LOOKBACK_DAYS__ days (6-month window) • Updated __GENERATED_AT__ • Star ratings, platforms, Google Calendar reminders &amp; watchlist.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button id="sync-btn" onclick="openSyncModal()" class="px-3 py-1.5 rounded-md text-xs font-medium bg-[var(--card)] border border-[var(--border)] hover:border-[var(--primary)] transition">
          ☁️ Sync Off
        </button>
        <button onclick="toggleTheme()" class="px-3 py-1.5 rounded-md text-xs font-medium bg-[var(--card)] border border-[var(--border)] hover:border-[var(--primary)] transition">
          Toggle Theme
        </button>
        <button onclick="exportState()" class="px-3 py-1.5 rounded-md text-xs font-medium bg-[var(--card)] border border-[var(--border)] hover:border-[var(--primary)] transition">
          Export Watchlist JSON
        </button>
      </div>
    </header>

    <!-- Summary Stats -->
    <section id="stats-bar" class="grid grid-cols-2 md:grid-cols-4 gap-3"></section>

    <!-- Navigation Tabs -->
    <nav class="flex flex-wrap items-center gap-2 border-b border-[var(--border)] pb-3">
      <button data-tab="reviews" onclick="setTab('reviews')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        Latest Reviews
      </button>
      <button data-tab="top-rated" onclick="setTab('top-rated')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        Best Rated (Date Order)
      </button>
      <button data-tab="reminders" onclick="setTab('reminders')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        Reminders &amp; Ticket Drops
      </button>
      <button data-tab="watchlist" onclick="setTab('watchlist')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        My Watchlist &amp; Archive
      </button>
      <button data-tab="experiences" onclick="setTab('experiences')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        Experiences &amp; Points (UK)
      </button>
      <button data-tab="dining" onclick="setTab('dining')" class="tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition">
        Dining (London Deals)
      </button>
    </nav>

    <!-- Filters Bar -->
    <section id="filters-bar" class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-2.5 flex flex-wrap lg:flex-nowrap items-center gap-2">
      <input
        id="search-input"
        type="text"
        placeholder="Search title, critic, genre, platform..."
        oninput="render()"
        class="flex-1 min-w-[160px] px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] focus:outline-none focus:border-[var(--primary)]"
      />
      <select id="type-filter" onchange="render()" class="px-2 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] shrink-0">
        <option value="all">All Types</option>
        <option value="Movie">Movies Only</option>
        <option value="TV">TV Only</option>
      </select>
      <select id="rating-filter" onchange="render()" class="px-2 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] shrink-0">
        <option value="0">All Ratings</option>
        <option value="5">5★ Only</option>
        <option value="4">4★ &amp; Above</option>
        <option value="3">3★ &amp; Above</option>
      </select>
      <select id="platform-filter" onchange="render()" class="px-2 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] max-w-[165px] truncate shrink-0">
        <option value="all">All Platforms</option>
      </select>
      <select id="period-filter" onchange="render()" class="px-2 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] shrink-0">
        <option value="7" selected>Last 7 days</option>
        <option value="30">Last 30 days</option>
        <option value="90">Last 3 months</option>
        <option value="all">Last 6 months</option>
      </select>
    </section>

    <!-- Main Content -->
    <main id="main-content" class="space-y-4"></main>
  </div>

  <!-- Review / Note Modal -->
  <div id="note-modal" class="fixed inset-0 bg-black/60 hidden items-center justify-center p-4 z-50">
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl max-w-md w-full p-5 space-y-4 shadow-xl">
      <div class="flex items-start justify-between gap-3">
        <div>
          <h3 id="modal-title" class="text-sm font-bold"></h3>
          <p id="modal-subtitle" class="text-xs text-[var(--muted-foreground)] mt-0.5"></p>
        </div>
        <button onclick="closeModal()" class="text-xs text-[var(--muted-foreground)] hover:text-[var(--foreground)]">✕</button>
      </div>

      <div class="space-y-3">
        <div>
          <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">Status</label>
          <select id="modal-status" class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)]">
            <option value="watchlist">To Watch</option>
            <option value="seen">Seen</option>
            <option value="archived">Archived</option>
          </select>
        </div>

        <div>
          <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">My Rating</label>
          <div id="modal-stars" class="flex items-center gap-1.5 text-lg cursor-pointer"></div>
        </div>

        <div>
          <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">Short Personal Review / Notes</label>
          <textarea id="modal-note" rows="3" placeholder="e.g., Loved the cinematography, watch with friends..." class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)] focus:outline-none focus:border-[var(--primary)]"></textarea>
        </div>

        <div class="grid grid-cols-2 gap-2">
          <div>
            <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">Custom Reminder Date</label>
            <input id="modal-reminder-date" type="date" class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)]" />
          </div>
          <div>
            <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">Reminder Label</label>
            <input id="modal-reminder-label" type="text" placeholder="e.g., BFI Presale / Stream" class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)]" />
          </div>
        </div>
      </div>

      <div class="flex items-center justify-between pt-2 border-t border-[var(--border)]">
        <button onclick="removeFromWatchlist()" class="text-xs text-[var(--error)] hover:underline">
          Remove from Watchlist
        </button>
        <div class="flex items-center gap-2">
          <button onclick="closeModal()" class="px-3 py-1.5 rounded-md text-xs border border-[var(--border)]">Cancel</button>
          <button onclick="saveModal()" class="px-3 py-1.5 rounded-md text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">Save</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Cross-Device Sync Modal -->
  <div id="sync-modal" class="fixed inset-0 bg-black/60 hidden items-center justify-center p-4 z-50">
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl max-w-md w-full p-5 space-y-4 shadow-xl">
      <div class="flex items-start justify-between gap-3">
        <div>
          <h3 class="text-sm font-bold">Cross-Device Sync (Desktop ↔ Android)</h3>
          <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Syncs your Watchlist, Seen status, Ratings, Notes &amp; Archive via a private GitHub Gist.</p>
        </div>
        <button onclick="closeSyncModal()" class="text-xs text-[var(--muted-foreground)] hover:text-[var(--foreground)]">✕</button>
      </div>

      <div class="space-y-3">
        <div>
          <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">GitHub Token (Gist permission)</label>
          <input id="sync-token-input" type="password" placeholder="ghp_... or github_pat_..." class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)]" />
        </div>
        <div>
          <label class="block text-xs font-medium text-[var(--muted-foreground)] mb-1">Private Gist ID (leave blank to auto-create)</label>
          <input id="sync-gist-input" type="text" placeholder="Auto-created on first sync" class="w-full px-2.5 py-1.5 rounded-md text-xs bg-[var(--background)] border border-[var(--border)]" />
        </div>
        <div id="sync-modal-status" class="text-xs text-[var(--muted-foreground)]"></div>
        <div id="sync-mobile-box" class="hidden pt-1">
          <button onclick="copyMobileSyncLink()" class="w-full px-3 py-1.5 rounded-md text-xs font-medium border border-[var(--warning)] text-[var(--warning)] hover:bg-[var(--warning)]/10">
            📱 Copy One-Tap Android Sync Link
          </button>
          <p class="text-[11px] text-[var(--muted-foreground)] mt-1">Open this link once on your Android browser to link it automatically.</p>
        </div>
      </div>

      <div class="flex items-center justify-between pt-2 border-t border-[var(--border)]">
        <button onclick="disconnectSync()" class="text-xs text-[var(--error)] hover:underline">Disconnect</button>
        <div class="flex items-center gap-2">
          <button onclick="closeSyncModal()" class="px-3 py-1.5 rounded-md text-xs border border-[var(--border)]">Close</button>
          <button onclick="saveSyncSettings()" class="px-3 py-1.5 rounded-md text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">Save &amp; Sync Now</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    const STORAGE_KEY = 'guardian_entertainment_dashboard_v1';
    const SYNC_KEY = 'guardian_entertainment_sync_v1';
    const SYNC_FILENAME = 'entertainment-watchlist-sync.json';
    const GENERATED_AT = '__GENERATED_AT__';
    const REVIEWS_DATA = __REVIEWS_JSON__;
    const EXPERIENCES_DATA = __EXPERIENCES_JSON__;
    const DINING_DATA = __DINING_JSON__;
    const DINING_META = __DINING_META_JSON__;

    let syncConfig = loadSyncConfig();
    consumeHashSync();
    let state = loadState();
    let editingId = null;
    let modalRating = 0;
    let syncTimer = null;

    function loadSyncConfig() {
      try {
        const raw = localStorage.getItem(SYNC_KEY);
        if (raw) return JSON.parse(raw);
      } catch (e) {}
      return { token: '', gistId: '' };
    }

    function saveSyncConfig() {
      try { localStorage.setItem(SYNC_KEY, JSON.stringify(syncConfig)); } catch (e) {}
    }

    function consumeHashSync() {
      if (window.location.hash && window.location.hash.includes('sync=')) {
        const params = new URLSearchParams(window.location.hash.slice(1));
        const token = params.get('sync') || '';
        const gistId = params.get('gist') || '';
        if (token && gistId) {
          syncConfig = { token, gistId };
          saveSyncConfig();
        }
        history.replaceState(null, '', window.location.pathname + window.location.search);
      }
    }

    function setSyncBadge(text, isError = false) {
      const btn = document.getElementById('sync-btn');
      if (!btn) return;
      btn.textContent = text;
      btn.style.borderColor = isError ? 'var(--error)' : (syncConfig.token && syncConfig.gistId ? 'var(--success)' : 'var(--border)');
    }

    function mergeItems(localItems, remoteItems) {
      const merged = { ...localItems };
      for (const [id, rItem] of Object.entries(remoteItems || {})) {
        const lItem = merged[id];
        if (!lItem || (rItem.updatedAt || '') > (lItem.updatedAt || '')) {
          merged[id] = rItem;
        }
      }
      return merged;
    }

    async function ensureGist() {
      if (syncConfig.gistId) return syncConfig.gistId;
      const resp = await fetch('https://api.github.com/gists', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${syncConfig.token}`,
          'Accept': 'application/vnd.github+json',
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          description: 'Entertainment Dashboard Cross-Device Watchlist Sync',
          public: false,
          files: { [SYNC_FILENAME]: { content: JSON.stringify({ updatedAt: new Date().toISOString(), items: state.items }, null, 2) } }
        })
      });
      if (!resp.ok) throw new Error(`Gist create failed (${resp.status})`);
      const data = await resp.json();
      syncConfig.gistId = data.id;
      saveSyncConfig();
      return syncConfig.gistId;
    }

    async function syncPull(pushAfterMerge = false) {
      if (!syncConfig.token) { setSyncBadge('☁️ Sync Off'); return; }
      try {
        setSyncBadge('☁️ Syncing...');
        const gistId = await ensureGist();
        const resp = await fetch(`https://api.github.com/gists/${gistId}`, {
          headers: { 'Authorization': `Bearer ${syncConfig.token}`, 'Accept': 'application/vnd.github+json' },
          cache: 'no-store'
        });
        if (!resp.ok) throw new Error(`Sync failed (${resp.status})`);
        const gist = await resp.json();
        const file = gist.files?.[SYNC_FILENAME] || Object.values(gist.files || {})[0];
        if (file?.content) {
          const remote = JSON.parse(file.content);
          state.items = mergeItems(state.items, remote.items || {});
          try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) {}
          render();
        }
        if (pushAfterMerge) await syncPush();
        else setSyncBadge(`☁️ Synced ${new Date().toTimeString().slice(0, 5)}`);
      } catch (err) {
        setSyncBadge('⚠️ Sync Error', true);
        const statusEl = document.getElementById('sync-modal-status');
        if (statusEl) statusEl.textContent = err.message;
      }
    }

    async function syncPush() {
      if (!syncConfig.token) return;
      try {
        setSyncBadge('☁️ Saving...');
        const gistId = await ensureGist();
        const resp = await fetch(`https://api.github.com/gists/${gistId}`, {
          method: 'PATCH',
          headers: {
            'Authorization': `Bearer ${syncConfig.token}`,
            'Accept': 'application/vnd.github+json',
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            files: { [SYNC_FILENAME]: { content: JSON.stringify({ updatedAt: new Date().toISOString(), items: state.items }, null, 2) } }
          })
        });
        if (!resp.ok) throw new Error(`Push failed (${resp.status})`);
        setSyncBadge(`☁️ Synced ${new Date().toTimeString().slice(0, 5)}`);
      } catch (err) {
        setSyncBadge('⚠️ Sync Error', true);
      }
    }

    function scheduleSyncPush() {
      if (!syncConfig.token) return;
      clearTimeout(syncTimer);
      syncTimer = setTimeout(() => syncPush(), 600);
    }

    function openSyncModal() {
      document.getElementById('sync-token-input').value = syncConfig.token || '';
      document.getElementById('sync-gist-input').value = syncConfig.gistId || '';
      document.getElementById('sync-modal-status').textContent = syncConfig.gistId ? `Connected to Gist ${syncConfig.gistId}` : '';
      document.getElementById('sync-mobile-box').classList.toggle('hidden', !(syncConfig.token && syncConfig.gistId));
      const m = document.getElementById('sync-modal');
      m.classList.remove('hidden'); m.classList.add('flex');
    }

    function closeSyncModal() {
      const m = document.getElementById('sync-modal');
      m.classList.add('hidden'); m.classList.remove('flex');
    }

    async function saveSyncSettings() {
      syncConfig.token = document.getElementById('sync-token-input').value.trim();
      syncConfig.gistId = document.getElementById('sync-gist-input').value.trim();
      saveSyncConfig();
      if (!syncConfig.token) { setSyncBadge('☁️ Sync Off'); closeSyncModal(); return; }
      await syncPull(true);
      document.getElementById('sync-gist-input').value = syncConfig.gistId || '';
      document.getElementById('sync-modal-status').textContent = syncConfig.gistId ? `Synced with Gist ${syncConfig.gistId}` : '';
      document.getElementById('sync-mobile-box').classList.toggle('hidden', !(syncConfig.token && syncConfig.gistId));
    }

    function disconnectSync() {
      syncConfig = { token: '', gistId: '' };
      saveSyncConfig();
      setSyncBadge('☁️ Sync Off');
      closeSyncModal();
    }

    function copyMobileSyncLink() {
      const base = window.location.origin + window.location.pathname;
      const link = `${base}#sync=${encodeURIComponent(syncConfig.token)}&gist=${encodeURIComponent(syncConfig.gistId)}`;
      navigator.clipboard?.writeText(link);
      document.getElementById('sync-modal-status').textContent = 'Mobile sync link copied! Open it once on your Android browser.';
    }

    function loadState() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          return { expSource: 'all', expUkOnly: false, ...parsed };
        }
      } catch (e) {}
      return { activeTab: 'reviews', watchlistFilter: 'all', expSource: 'all', expUkOnly: false, items: {} };
    }

    function saveState(syncRemote = false) {
      try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) {}
      if (syncRemote) scheduleSyncPush();
    }

    function toggleTheme() {
      document.documentElement.classList.toggle('light');
    }

    function setTab(tab) { state.activeTab = tab; saveState(); render(); }
    function setWatchlistFilter(f) { state.watchlistFilter = f; saveState(); render(); }

    function renderStars(count, max = 5) {
      let html = '<span class="inline-flex items-center tracking-tight" aria-label="' + count + ' out of 5 stars">';
      for (let i = 1; i <= max; i++) {
        html += `<span class="${i <= count ? 'star-filled' : 'star-empty'}">★</span>`;
      }
      return html + '</span>';
    }

    function daysUntil(dateStr) {
      const today = new Date(GENERATED_AT + 'T00:00:00');
      const target = new Date(dateStr + 'T00:00:00');
      return Math.round((target - today) / (1000 * 60 * 60 * 24));
    }

    function formatBadgeDate(dateStr) {
      const diff = daysUntil(dateStr);
      if (diff === 0) return { text: 'Today', cls: 'bg-[var(--success)]/15 text-[var(--success)] border-[var(--success)]/30' };
      if (diff === 1) return { text: 'Tomorrow', cls: 'bg-[var(--warning)]/15 text-[var(--warning)] border-[var(--warning)]/30' };
      if (diff > 1 && diff <= 7) return { text: `In ${diff} days`, cls: 'bg-[var(--primary)]/15 text-[var(--primary)] border-[var(--primary)]/30' };
      if (diff > 7) return { text: dateStr, cls: 'bg-[var(--secondary)] text-[var(--secondary-foreground)] border-[var(--border)]' };
      return { text: 'Released', cls: 'bg-[var(--secondary)] text-[var(--muted-foreground)] border-[var(--border)]' };
    }

    function populatePlatformFilter() {
      const select = document.getElementById('platform-filter');
      const current = select.value;
      const platforms = [...new Set(REVIEWS_DATA.map(r => r.platform))].sort();
      select.innerHTML = '<option value="all">All Platforms</option>' +
        platforms.map(p => `<option value="${p}">${p}</option>`).join('');
      if (platforms.includes(current)) select.value = current;
    }

    function getFilteredReviews() {
      const q = (document.getElementById('search-input')?.value || '').toLowerCase().trim();
      const type = document.getElementById('type-filter')?.value || 'all';
      const minRating = parseInt(document.getElementById('rating-filter')?.value || '0', 10);
      const platform = document.getElementById('platform-filter')?.value || 'all';
      const period = document.getElementById('period-filter')?.value || 'all';
      const today = new Date(GENERATED_AT + 'T23:59:59');

      return REVIEWS_DATA.filter(r => {
        if (type !== 'all' && r.type !== type) return false;
        if (r.stars < minRating) return false;
        if (platform !== 'all' && r.platform !== platform) return false;
        if (period !== 'all') {
          const days = parseInt(period, 10);
          const reviewDt = new Date(r.reviewDate + 'T00:00:00');
          if ((today - reviewDt) / (1000 * 60 * 60 * 24) > days) return false;
        }
        if (q) {
          const hay = `${r.title} ${r.critic} ${r.genre} ${r.platform} ${r.verdict}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
    }

    function googleCalendarUrl(title, dateStr, description) {
      const start = dateStr.replace(/-/g, '');
      const endDt = new Date(dateStr + 'T00:00:00');
      endDt.setDate(endDt.getDate() + 1);
      const end = endDt.toISOString().slice(0, 10).replace(/-/g, '');
      const params = new URLSearchParams({
        action: 'TEMPLATE',
        text: title,
        dates: `${start}/${end}`,
        details: description
      });
      return `https://calendar.google.com/calendar/render?${params.toString()}`;
    }

    function downloadICS(title, dateStr, description) {
      const cleanDate = dateStr.replace(/-/g, '');
      const ics = [
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Guardian Entertainment Tracker//EN',
        'BEGIN:VEVENT', `UID:${Date.now()}@guardian-tracker`, `DTSTAMP:${cleanDate}T090000Z`,
        `DTSTART;VALUE=DATE:${cleanDate}`, `SUMMARY:${title}`, `DESCRIPTION:${description.replace(/\n/g, ' ')}`,
        'END:VEVENT', 'END:VCALENDAR'
      ].join('\r\n');
      const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.ics`;
      a.click();
      URL.revokeObjectURL(url);
    }

    function activeItem(id) {
      const it = state.items[id];
      return (it && !it.deleted) ? it : null;
    }

    function quickToggleWatchlist(id) {
      if (activeItem(id)) { openModal(id); return; }
      const item = REVIEWS_DATA.find(r => r.id === id);
      state.items[id] = {
        status: 'watchlist', myRating: 0, note: '',
        reminderDate: item?.ticketEvent?.date || item?.releaseDate || '',
        reminderLabel: item?.ticketEvent ? `${item.ticketEvent.type} (${item.ticketEvent.venue})` : 'Release Date',
        updatedAt: new Date().toISOString()
      };
      saveState(true); render();
    }

    function quickMarkSeen(id) {
      const cur = activeItem(id);
      if (!cur) state.items[id] = { status: 'seen', myRating: 0, note: '', reminderDate: '', reminderLabel: '', updatedAt: new Date().toISOString() };
      else {
        state.items[id].status = cur.status === 'seen' ? 'watchlist' : 'seen';
        state.items[id].updatedAt = new Date().toISOString();
      }
      saveState(true); render();
    }

    function quickArchive(id) {
      const cur = activeItem(id);
      if (!cur) state.items[id] = { status: 'archived', myRating: 0, note: '', reminderDate: '', reminderLabel: '', updatedAt: new Date().toISOString() };
      else {
        state.items[id].status = cur.status === 'archived' ? 'watchlist' : 'archived';
        state.items[id].updatedAt = new Date().toISOString();
      }
      saveState(true); render();
    }

    function exportState() {
      const payload = {
        exportedAt: new Date().toISOString(),
        watchlist: Object.entries(state.items).filter(([, m]) => !m.deleted).map(([id, meta]) => {
          const r = REVIEWS_DATA.find(x => x.id === id);
          return { id, title: r?.title, guardianStars: r?.stars, ...meta };
        })
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = 'guardian-watchlist-export.json'; a.click();
      URL.revokeObjectURL(url);
    }

    function openModal(id) {
      editingId = id;
      const review = REVIEWS_DATA.find(r => r.id === id);
      const userMeta = activeItem(id) || {
        status: 'watchlist', myRating: 0, note: '',
        reminderDate: review.ticketEvent?.date || review.releaseDate || '',
        reminderLabel: review.ticketEvent?.type || 'Release'
      };
      document.getElementById('modal-title').textContent = review.title;
      document.getElementById('modal-subtitle').textContent = `${review.type} • Guardian ${review.stars}★ • ${review.platform}`;
      document.getElementById('modal-status').value = userMeta.status;
      document.getElementById('modal-note').value = userMeta.note || '';
      document.getElementById('modal-reminder-date').value = userMeta.reminderDate || '';
      document.getElementById('modal-reminder-label').value = userMeta.reminderLabel || '';
      modalRating = userMeta.myRating || 0;
      renderModalStars();
      const modal = document.getElementById('note-modal');
      modal.classList.remove('hidden'); modal.classList.add('flex');
    }

    function renderModalStars() {
      document.getElementById('modal-stars').innerHTML = [1, 2, 3, 4, 5].map(n =>
        `<span onclick="setModalRating(${n})" class="${n <= modalRating ? 'star-filled' : 'star-empty'} hover:scale-110 transition">★</span>`
      ).join('') + `<span class="text-xs text-[var(--muted-foreground)] ml-2">${modalRating ? modalRating + '/5' : 'Unrated'}</span>`;
    }

    function setModalRating(n) { modalRating = n; renderModalStars(); }

    function saveModal() {
      if (!editingId) return;
      state.items[editingId] = {
        status: document.getElementById('modal-status').value,
        myRating: modalRating,
        note: document.getElementById('modal-note').value.trim(),
        reminderDate: document.getElementById('modal-reminder-date').value,
        reminderLabel: document.getElementById('modal-reminder-label').value.trim(),
        updatedAt: new Date().toISOString()
      };
      saveState(true); closeModal(); render();
    }

    function removeFromWatchlist() {
      if (editingId && state.items[editingId]) {
        state.items[editingId] = { deleted: true, updatedAt: new Date().toISOString() };
        saveState(true);
      }
      closeModal(); render();
    }

    function closeModal() {
      const modal = document.getElementById('note-modal');
      modal.classList.add('hidden'); modal.classList.remove('flex'); editingId = null;
    }

    function renderStats() {
      const fiveStarCount = REVIEWS_DATA.filter(r => r.stars === 5).length;
      const entries = Object.values(state.items).filter(i => !i.deleted);
      const stats = [
        { label: 'Reviews (6-Mo Window)', value: REVIEWS_DATA.length, sub: `${fiveStarCount} rated 5★` },
        { label: 'On Watchlist', value: entries.filter(i => i.status === 'watchlist').length, sub: 'To watch' },
        { label: 'Seen & Rated', value: entries.filter(i => i.status === 'seen').length, sub: 'Completed' },
        { label: 'Ticket / Presale Drops', value: REVIEWS_DATA.filter(r => r.ticketEvent && daysUntil(r.ticketEvent.date) >= 0).length, sub: 'Upcoming alerts' }
      ];
      document.getElementById('stats-bar').innerHTML = stats.map(s => `
        <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-3">
          <div class="text-xs text-[var(--muted-foreground)]">${s.label}</div>
          <div class="text-xl font-bold mt-0.5 tabular-nums">${s.value}</div>
          <div class="text-xs text-[var(--muted-foreground)] mt-0.5">${s.sub}</div>
        </div>
      `).join('');
    }

    function renderReviewCard(r) {
      const userItem = activeItem(r.id);
      const badge = formatBadgeDate(r.releaseDate);
      const statusPill = userItem
        ? userItem.status === 'seen' ? '<span class="px-2 py-0.5 rounded text-xs font-medium bg-[var(--success)]/15 text-[var(--success)]">Seen</span>'
          : userItem.status === 'archived' ? '<span class="px-2 py-0.5 rounded text-xs font-medium bg-[var(--secondary)] text-[var(--muted-foreground)]">Archived</span>'
          : '<span class="px-2 py-0.5 rounded text-xs font-medium bg-[var(--primary)]/15 text-[var(--primary)]">In Watchlist</span>'
        : '';

      const posterHtml = r.posterUrl
        ? `<img src="${r.posterUrl}" alt="${r.title} poster" loading="lazy" class="w-14 h-20 object-cover rounded-md border border-[var(--border)] shrink-0 bg-[var(--secondary)]" />`
        : `<div class="w-14 h-20 rounded-md border border-[var(--border)] bg-[var(--secondary)] shrink-0 flex items-center justify-center text-lg" aria-hidden="true">${r.type === 'Movie' ? '🎞️' : '📺'}</div>`;

      return `
        <article class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-3.5 flex flex-col justify-between gap-2.5 hover:border-[var(--primary)]/60 transition">
          <div class="space-y-2">
            <div class="flex items-start gap-3">
              ${posterHtml}
              <div class="flex-1 min-w-0 space-y-1">
                <div class="flex items-center justify-between gap-2">
                  <div class="flex flex-wrap items-center gap-1">
                    <span class="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-[var(--secondary)] text-[var(--secondary-foreground)]">${r.type}</span>
                    <span class="px-1.5 py-0.5 rounded text-[11px] border ${badge.cls}">${badge.text}</span>
                    ${statusPill}
                  </div>
                  <div class="text-sm leading-none shrink-0">${renderStars(r.stars)}</div>
                </div>
                <h3 class="text-sm font-bold leading-snug truncate"><a href="${r.guardianUrl}" target="_blank" rel="noopener noreferrer" class="hover:underline">${r.title}</a></h3>
                <p class="text-[11px] text-[var(--muted-foreground)] truncate">
                  ${r.genre}${r.runtime ? ` • ${r.runtime}` : ''} • ${r.critic} (${r.reviewDate})
                </p>
              </div>
            </div>
            <p class="text-xs text-[var(--foreground)]/90 line-clamp-2">${r.verdict}</p>
            <div class="text-[11px] text-[var(--muted-foreground)] flex flex-wrap items-center justify-between gap-x-3 gap-y-1 pt-0.5">
              <span class="truncate"><strong class="text-[var(--foreground)]">Platform:</strong> ${r.platform}</span>
              <span><strong class="text-[var(--foreground)]">Release:</strong> ${r.releaseDate}</span>
            </div>
            ${r.trailerUrl ? `<div class="text-xs pt-0.5"><a href="${r.trailerUrl}" target="_blank" rel="noopener noreferrer" class="font-medium text-[var(--primary)] hover:underline">▶ Watch Trailer</a></div>` : ''}
            ${r.ticketEvent ? `<div class="px-2.5 py-1 rounded bg-[var(--warning)]/10 border border-[var(--warning)]/30 text-[11px]"><span class="font-semibold text-[var(--warning)]">${r.ticketEvent.type}:</span> ${r.ticketEvent.date} — ${r.ticketEvent.venue}</div>` : ''}
            ${userItem?.note ? `<div class="px-2.5 py-1 rounded bg-[var(--background)] border border-[var(--border)] text-[11px] italic">"${userItem.note}" ${userItem.myRating ? `(${userItem.myRating}★)` : ''}</div>` : ''}
          </div>
          <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[var(--border)]">
            <div class="flex items-center gap-1.5">
              <button onclick="quickToggleWatchlist('${r.id}')" class="px-2.5 py-1 rounded text-xs font-medium ${userItem ? 'bg-[var(--secondary)] text-[var(--foreground)]' : 'bg-[var(--primary)] text-[var(--primary-foreground)]'}">${userItem ? 'Edit / Notes' : '+ Watchlist'}</button>
              <button onclick="quickMarkSeen('${r.id}')" class="px-2.5 py-1 rounded text-xs border border-[var(--border)] hover:border-[var(--success)]">${userItem?.status === 'seen' ? '✓ Seen' : 'Mark Seen'}</button>
            </div>
            <div class="flex items-center gap-2">
              <a href="${googleCalendarUrl(r.title, r.ticketEvent?.date || r.releaseDate, `${r.platform} — Guardian ${r.stars}★`)}" target="_blank" rel="noopener noreferrer" class="text-xs font-medium text-[var(--link)] hover:underline">+ Google Calendar</a>
              <button onclick="downloadICS('${r.title.replace(/'/g, "\\'")}', '${r.ticketEvent?.date || r.releaseDate}', '${r.platform} — Guardian ${r.stars}★')" class="text-xs text-[var(--muted-foreground)] hover:text-[var(--foreground)]">(.ics)</button>
            </div>
          </div>
        </article>
      `;
    }

    function renderReviewsTab() {
      const list = getFilteredReviews();
      if (!list.length) return `<div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-8 text-center text-xs text-[var(--muted-foreground)]">No reviews match your current filters.</div>`;
      return `<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">${list.map(renderReviewCard).join('')}</div>`;
    }

    function renderTopRatedTab() {
      const list = getFilteredReviews().filter(r => r.stars >= 4).sort((a, b) => a.releaseDate.localeCompare(b.releaseDate));
      if (!list.length) return `<div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-8 text-center text-xs text-[var(--muted-foreground)]">No 4★/5★ items match your filters.</div>`;
      return `
        <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg overflow-hidden">
          <div class="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between">
            <h2 class="text-sm font-bold">Best Rated (4★ &amp; 5★) — Chronological Release Order</h2>
            <span class="text-xs text-[var(--muted-foreground)]">${list.length} picks</span>
          </div>
          <div class="divide-y divide-[var(--border)]">
            ${list.map(r => {
              const userItem = activeItem(r.id);
              const badge = formatBadgeDate(r.releaseDate);
              return `
                <div class="p-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3">
                  <div class="flex items-start md:items-center gap-3">
                    <div class="w-24 shrink-0">
                      <div class="text-xs font-mono font-semibold">${r.releaseDate}</div>
                      <span class="inline-block mt-0.5 px-1.5 py-0.5 rounded text-[11px] border ${badge.cls}">${badge.text}</span>
                    </div>
                    ${r.posterUrl ? `<img src="${r.posterUrl}" alt="${r.title}" loading="lazy" class="w-9 h-12 object-cover rounded border border-[var(--border)] shrink-0" />` : ''}
                    <div>
                      <div class="flex flex-wrap items-center gap-2">
                        <span class="text-sm">${renderStars(r.stars)}</span>
                        <a href="${r.guardianUrl}" target="_blank" rel="noopener noreferrer" class="text-sm font-bold hover:underline">${r.title}</a>
                        <span class="px-1.5 py-0.5 rounded text-xs bg-[var(--secondary)]">${r.type}</span>
                      </div>
                      <div class="text-xs text-[var(--muted-foreground)] mt-0.5">
                        ${r.genre}${r.runtime ? ` • ${r.runtime}` : ''} • ${r.platform}${r.trailerUrl ? ` • <a href="${r.trailerUrl}" target="_blank" rel="noopener noreferrer" class="text-[var(--primary)] hover:underline">▶ Trailer</a>` : ''}
                      </div>
                    </div>
                  </div>
                  <div class="flex items-center gap-2 shrink-0">
                    <button onclick="quickToggleWatchlist('${r.id}')" class="px-2.5 py-1 rounded text-xs font-medium ${userItem ? 'bg-[var(--secondary)]' : 'bg-[var(--primary)] text-[var(--primary-foreground)]'}">${userItem ? 'Edit / Notes' : '+ Watchlist'}</button>
                    <a href="${googleCalendarUrl(r.title, r.releaseDate, `${r.platform} — Guardian ${r.stars}★`)}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-medium border border-[var(--border)] text-[var(--link)]">+ Google Calendar</a>
                    <button onclick="downloadICS('${r.title.replace(/'/g, "\\'")}', '${r.releaseDate}', '${r.platform}')" class="px-2 py-1 rounded text-xs border border-[var(--border)] text-[var(--muted-foreground)]">.ics</button>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>
      `;
    }

    function renderRemindersTab() {
      const reminders = [];
      REVIEWS_DATA.forEach(r => {
        if (r.ticketEvent) reminders.push({ id: r.id, title: r.title, stars: r.stars, date: r.ticketEvent.date, kind: r.ticketEvent.type, detail: `${r.ticketEvent.venue} — ${r.ticketEvent.note}`, source: 'Ticket / Presale' });
        const u = activeItem(r.id);
        if (u?.reminderDate) reminders.push({ id: r.id, title: r.title, stars: r.stars, date: u.reminderDate, kind: u.reminderLabel || 'Personal Reminder', detail: `${r.platform}${u.note ? ' — ' + u.note : ''}`, source: 'My Reminder' });
      });
      reminders.sort((a, b) => a.date.localeCompare(b.date));
      return `
        <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg overflow-hidden">
          <div class="px-4 py-3 border-b border-[var(--border)]">
            <h2 class="text-sm font-bold">Upcoming Ticket Drops, Presales &amp; Release Reminders</h2>
            <p class="text-xs text-[var(--muted-foreground)]">Click "+ Google Calendar" to open a pre-filled event directly in Google Calendar.</p>
          </div>
          <div class="divide-y divide-[var(--border)]">
            ${reminders.length ? reminders.map(rem => {
              const badge = formatBadgeDate(rem.date);
              return `
                <div class="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div class="space-y-1">
                    <div class="flex flex-wrap items-center gap-2">
                      <span class="px-2 py-0.5 rounded text-xs border ${badge.cls}">${badge.text}</span>
                      <span class="px-2 py-0.5 rounded text-xs font-semibold bg-[var(--warning)]/15 text-[var(--warning)]">${rem.kind}</span>
                      <span class="text-xs text-[var(--muted-foreground)]">${rem.source}</span>
                    </div>
                    <div class="text-sm font-bold">${rem.title} <span class="text-xs font-normal ml-1">${renderStars(rem.stars)}</span></div>
                    <div class="text-xs text-[var(--muted-foreground)]">${rem.date} • ${rem.detail}</div>
                  </div>
                  <div class="flex items-center gap-2 shrink-0">
                    <button onclick="openModal('${rem.id}')" class="px-2.5 py-1 rounded text-xs border border-[var(--border)]">Edit</button>
                    <a href="${googleCalendarUrl(`${rem.title} (${rem.kind})`, rem.date, rem.detail)}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">+ Google Calendar</a>
                    <button onclick="downloadICS('${rem.title.replace(/'/g, "\\'")} (${rem.kind})', '${rem.date}', '${rem.detail.replace(/'/g, "\\'")}')" class="px-2 py-1 rounded text-xs border border-[var(--border)] text-[var(--muted-foreground)]">.ics</button>
                  </div>
                </div>
              `;
            }).join('') : '<div class="p-8 text-center text-xs text-[var(--muted-foreground)]">No upcoming reminders yet.</div>'}
          </div>
        </div>
      `;
    }

    function renderWatchlistTab() {
      const entries = Object.entries(state.items)
        .filter(([, meta]) => !meta.deleted)
        .map(([id, meta]) => ({ review: REVIEWS_DATA.find(r => r.id === id), meta }))
        .filter(x => x.review)
        .filter(x => state.watchlistFilter === 'all' || x.meta.status === state.watchlistFilter);
      const filterBtns = [
        { key: 'all', label: 'All Saved' }, { key: 'watchlist', label: 'To Watch' },
        { key: 'seen', label: 'Seen' }, { key: 'archived', label: 'Archived' }
      ];
      return `
        <div class="space-y-3">
          <div class="flex flex-wrap items-center gap-2">
            ${filterBtns.map(b => `<button onclick="setWatchlistFilter('${b.key}')" class="px-3 py-1 rounded-md text-xs font-medium border ${state.watchlistFilter === b.key ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-[var(--primary)]' : 'bg-[var(--card)] border-[var(--border)]'}">${b.label}</button>`).join('')}
          </div>
          ${entries.length === 0 ? `<div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-8 text-center text-xs text-[var(--muted-foreground)]">No items in this view yet. Add reviews from the Latest Reviews tab!</div>` : `
            <div class="space-y-2.5">
              ${entries.map(({ review, meta }) => `
                <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                  <div class="space-y-1">
                    <div class="flex flex-wrap items-center gap-2">
                      <a href="${review.guardianUrl}" target="_blank" rel="noopener noreferrer" class="text-sm font-bold hover:underline">${review.title}</a>
                      <span class="px-2 py-0.5 rounded text-xs bg-[var(--secondary)]">${review.type}</span>
                      <span class="text-xs text-[var(--muted-foreground)]">Guardian: ${renderStars(review.stars)}</span>
                      ${meta.myRating ? `<span class="text-xs text-[var(--foreground)]">• Mine: ${renderStars(meta.myRating)}</span>` : ''}
                    </div>
                    <div class="text-xs text-[var(--muted-foreground)]">${review.platform} • Release: ${review.releaseDate}</div>
                    ${meta.note ? `<p class="text-xs italic pt-1">"${meta.note}"</p>` : ''}
                  </div>
                  <div class="flex flex-wrap items-center gap-2 shrink-0">
                    <button onclick="quickMarkSeen('${review.id}')" class="px-2.5 py-1 rounded text-xs border border-[var(--border)]">${meta.status === 'seen' ? '✓ Seen' : 'Mark Seen'}</button>
                    <button onclick="quickArchive('${review.id}')" class="px-2.5 py-1 rounded text-xs border border-[var(--border)]">${meta.status === 'archived' ? 'Unarchive' : 'Archive'}</button>
                    <button onclick="openModal('${review.id}')" class="px-2.5 py-1 rounded text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">Edit Note / Rating</button>
                  </div>
                </div>
              `).join('')}
            </div>
          `}
        </div>
      `;
    }

    function setExpSource(src) { state.expSource = src; saveState(); render(); }
    function toggleExpUkOnly() { state.expUkOnly = !state.expUkOnly; saveState(); render(); }

    function renderExperiencesTab() {
      const portals = [
        { name: 'Amex Experiences UK', url: 'https://www.americanexpress.com/en-gb/benefits/entertainment/' },
        { name: 'Mastercard Priceless', url: 'https://www.priceless.com/' },
        { name: 'Marriott Bonvoy Moments', url: 'https://moments.marriottbonvoy.com/en-us/search' }
      ];
      const sources = ['all', 'Amex Experiences', 'Mastercard Priceless', 'Marriott Bonvoy Moments'];
      const list = EXPERIENCES_DATA.filter(e => {
        if (state.expSource !== 'all' && e.source !== state.expSource) return false;
        if (state.expUkOnly && !e.isUK) return false;
        return true;
      });
      const ukCount = EXPERIENCES_DATA.filter(e => e.isUK).length;

      return `
        <div class="space-y-4">
          <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div>
              <h2 class="text-sm font-bold">Experiences &amp; Points Monitor <span class="ml-1.5 px-2 py-0.5 rounded text-[11px] bg-[var(--warning)]/20 text-[var(--warning)] border border-[var(--warning)]/40">🇬🇧 ${ukCount} UK Events Highlighted</span></h2>
              <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Amex Experiences UK, Mastercard Priceless &amp; Marriott Bonvoy Moments — UK locations are highlighted and sorted first.</p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              ${portals.map(p => `<a href="${p.url}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-medium border border-[var(--border)] text-[var(--link)] hover:border-[var(--primary)]">${p.name} ↗</a>`).join('')}
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-1.5">
              ${sources.map(s => `<button onclick="setExpSource('${s}')" class="px-3 py-1 rounded-md text-xs font-medium border ${state.expSource === s ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-[var(--primary)]' : 'bg-[var(--card)] border-[var(--border)]'}">${s === 'all' ? 'All Portals' : s}</button>`).join('')}
            </div>
            <button onclick="toggleExpUkOnly()" class="px-3 py-1 rounded-md text-xs font-semibold border ${state.expUkOnly ? 'bg-[var(--warning)] text-black border-[var(--warning)]' : 'bg-[var(--card)] border-[var(--border)] text-[var(--warning)]'}">
              ${state.expUkOnly ? '✓ Showing UK Only' : '🇬🇧 Highlight / UK Only'}
            </button>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
            ${list.map(e => `
              <article class="bg-[var(--card)] rounded-lg p-3.5 flex flex-col justify-between gap-2.5 border ${e.isUK ? 'border-[var(--warning)] shadow-[0_0_0_1px_rgba(251,191,36,0.25)]' : 'border-[var(--border)]'}">
                <div class="space-y-2">
                  <div class="flex items-center justify-between gap-2">
                    <span class="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--secondary)] text-[var(--secondary-foreground)]">${e.source}</span>
                    ${e.isUK
                      ? '<span class="px-2 py-0.5 rounded text-[11px] font-bold bg-[var(--warning)]/20 text-[var(--warning)] border border-[var(--warning)]/50">🇬🇧 UK EVENT</span>'
                      : `<span class="px-2 py-0.5 rounded text-[11px] text-[var(--muted-foreground)] border border-[var(--border)]">${e.location}</span>`}
                  </div>
                  <h3 class="text-sm font-bold leading-snug"><a href="${e.url}" target="_blank" rel="noopener noreferrer" class="hover:underline">${e.title}</a></h3>
                  <p class="text-xs text-[var(--foreground)]/90">${e.summary}</p>
                  <div class="text-[11px] text-[var(--muted-foreground)] space-y-0.5 pt-1">
                    <div><strong class="text-[var(--foreground)]">Location:</strong> ${e.location}</div>
                    <div><strong class="text-[var(--foreground)]">Access / Cost:</strong> ${e.cost} • ${e.category}</div>
                    <div><strong class="text-[var(--foreground)]">Timing:</strong> ${e.date}</div>
                  </div>
                </div>
                <div class="flex items-center justify-between pt-2 border-t border-[var(--border)] text-xs">
                  <a href="${e.url}" target="_blank" rel="noopener noreferrer" class="font-medium text-[var(--link)] hover:underline">Open Portal ↗</a>
                  ${/^\d{4}-\d{2}-\d{2}$/.test(e.date) ? `<a href="${googleCalendarUrl(e.title, e.date, `${e.source} — ${e.location} (${e.cost})`)}" target="_blank" rel="noopener noreferrer" class="font-medium text-[var(--primary)] hover:underline">+ Google Calendar</a>` : ''}
                </div>
              </article>
            `).join('')}
          </div>
        </div>
      `;
    }

    let diningQuery = '';
    let diningSource = 'all';

    function renderDiningTab() {
      const q = diningQuery.toLowerCase().trim();
      const sources = ['all', 'Travelzoo UK', 'Hot Dinners', 'First Table', 'TimeOut London'];
      const deals = (DINING_DATA || []).filter(d => {
        if (diningSource !== 'all' && d.source !== diningSource) return false;
        if (!q) return true;
        return `${d.source} ${d.title} ${d.location} ${d.price} ${d.when}`.toLowerCase().includes(q);
      });
      const timeoutStatus = DINING_META?.sources?.timeout?.status || 'unknown';
      const timeoutUrl = DINING_META?.sources?.timeout?.url || 'https://checkout.timeout.com/deals/london/restaurants-food';
      const travelzooUrl = DINING_META?.sources?.travelzoo?.url || 'https://www.travelzoo.com/uk/deals/restaurants-london/';

      return `
        <div class="space-y-4">
          <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div>
              <h2 class="text-sm font-bold">London Dining Deals &amp; Guides <span class="ml-1.5 px-2 py-0.5 rounded text-[11px] bg-[var(--success)]/15 text-[var(--success)] border border-[var(--success)]/30">${DINING_DATA.length} Live Items</span></h2>
              <p class="text-xs text-[var(--muted-foreground)] mt-0.5">
                Travelzoo UK, Hot Dinners Offers, First Table (50% off) &amp; TimeOut London roundups.
                ${timeoutStatus === 'cloudflare_challenge'
                  ? 'TimeOut Checkout uses a Cloudflare human check—use the button to open it directly.'
                  : ''}
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-2 shrink-0">
              <a href="${travelzooUrl}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-medium border border-[var(--border)] text-[var(--link)] hover:border-[var(--primary)]">Travelzoo ↗</a>
              <a href="${timeoutUrl}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">TimeOut Deals ↗</a>
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-1.5">
              ${sources.map(s => `<button onclick="diningSource = '${s}'; render();" class="px-3 py-1 rounded-md text-xs font-medium border ${diningSource === s ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-[var(--primary)]' : 'bg-[var(--card)] border-[var(--border)]'}">${s === 'all' ? 'All Sources' : s}</button>`).join('')}
            </div>
            <input
              type="text"
              value="${diningQuery.replace(/"/g, '&quot;')}"
              placeholder="Filter deals (e.g., Shard, Soho, 50%, £35)..."
              oninput="diningQuery = this.value; render();"
              class="flex-1 min-w-[200px] max-w-sm px-2.5 py-1.5 rounded-md text-xs bg-[var(--card)] border border-[var(--border)] text-[var(--foreground)] focus:outline-none focus:border-[var(--primary)]"
            />
          </div>

          ${deals.length === 0 ? `
            <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-8 text-center text-xs text-[var(--muted-foreground)]">
              No dining deals match your filter.
            </div>
          ` : `
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
              ${deals.map(d => `
                <article class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-3.5 flex flex-col justify-between gap-2.5 hover:border-[var(--primary)]/60 transition">
                  <div class="space-y-1.5">
                    <div class="flex items-center justify-between gap-2">
                      <span class="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--secondary)] text-[var(--secondary-foreground)]">${d.source}</span>
                      ${d.price ? `<span class="px-2 py-0.5 rounded text-xs font-bold bg-[var(--warning)]/20 text-[var(--warning)] border border-[var(--warning)]/40">${d.price}</span>` : ''}
                    </div>
                    <h3 class="text-sm font-bold leading-snug"><a href="${d.url}" target="_blank" rel="noopener noreferrer" class="hover:underline">${d.title}</a></h3>
                    <div class="text-[11px] text-[var(--muted-foreground)] space-y-0.5 pt-0.5">
                      <div><strong class="text-[var(--foreground)]">Location:</strong> ${d.location}</div>
                      <div><strong class="text-[var(--foreground)]">Valid:</strong> ${d.when}</div>
                    </div>
                  </div>
                  <div class="flex items-center justify-between pt-2 border-t border-[var(--border)] text-xs">
                    <a href="${d.url}" target="_blank" rel="noopener noreferrer" class="font-medium text-[var(--link)] hover:underline">View Deal ↗</a>
                  </div>
                </article>
              `).join('')}
            </div>
          `}
        </div>
      `;
    }

    function render() {
      populatePlatformFilter();
      renderStats();
      document.querySelectorAll('.tab-btn').forEach(btn => {
        const active = btn.dataset.tab === state.activeTab;
        btn.className = `tab-btn px-3.5 py-1.5 rounded-md text-xs font-semibold transition ${active ? 'bg-[var(--primary)] text-[var(--primary-foreground)]' : 'bg-[var(--card)] border border-[var(--border)] text-[var(--muted-foreground)] hover:text-[var(--foreground)]'}`;
      });
      const showFilters = state.activeTab === 'reviews' || state.activeTab === 'top-rated';
      document.getElementById('filters-bar').style.display = showFilters ? 'flex' : 'none';
      const main = document.getElementById('main-content');
      if (state.activeTab === 'reviews') main.innerHTML = renderReviewsTab();
      else if (state.activeTab === 'top-rated') main.innerHTML = renderTopRatedTab();
      else if (state.activeTab === 'reminders') main.innerHTML = renderRemindersTab();
      else if (state.activeTab === 'watchlist') main.innerHTML = renderWatchlistTab();
      else if (state.activeTab === 'experiences') main.innerHTML = renderExperiencesTab();
      else if (state.activeTab === 'dining') main.innerHTML = renderDiningTab();
    }

    render();
    if (syncConfig.token) syncPull(false);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible' && syncConfig.token) syncPull(false);
    });
  </script>
</body>
</html>
"""


def _compact_item(r: dict) -> dict:
    return {
        "title": r.get("title"),
        "type": r.get("type"),
        "stars": r.get("stars"),
        "platform": r.get("platform"),
        "genre": r.get("genre"),
        "runtime": r.get("runtime", ""),
        "reviewDate": r.get("reviewDate"),
        "releaseDate": r.get("releaseDate"),
        "verdict": r.get("verdict"),
        "guardianUrl": r.get("guardianUrl"),
        "trailerUrl": r.get("trailerUrl", ""),
    }


def build_dashboard(
    data_path: Path,
    out_path: Path,
    experiences_path: Path | None = None,
    dining_path: Path | None = None,
) -> Path:
    """Render static HTML dashboard and machine-readable JSON endpoints."""
    payload = json.loads(data_path.read_text(encoding="utf-8"))
    reviews = payload.get("reviews") or []
    generated_at = payload.get("generatedAt") or "2026-11-25"
    lookback_days = str(payload.get("lookbackDays") or 180)
    mode = (payload.get("mode") or "demo").upper()
    mode_badge = "LIVE GUARDIAN API" if mode == "LIVE" else "DEMO DATA (SET GUARDIAN_API_KEY)"

    exp_payload = {}
    experiences: list[dict] = []
    if experiences_path and experiences_path.exists():
        exp_payload = json.loads(experiences_path.read_text(encoding="utf-8"))
        experiences = exp_payload.get("events") or []

    dining_payload = {}
    dining_deals: list[dict] = []
    if dining_path and dining_path.exists():
        dining_payload = json.loads(dining_path.read_text(encoding="utf-8"))
        dining_deals = dining_payload.get("deals") or []

    html_out = (
        HTML_TEMPLATE.replace("__REVIEWS_JSON__", json.dumps(reviews))
        .replace("__EXPERIENCES_JSON__", json.dumps(experiences))
        .replace("__DINING_JSON__", json.dumps(dining_deals))
        .replace("__DINING_META_JSON__", json.dumps({"sources": dining_payload.get("sources") or {}}))
        .replace("__GENERATED_AT__", generated_at)
        .replace("__LOOKBACK_DAYS__", lookback_days)
        .replace("__MODE_BADGE__", mode_badge)
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")

    # Machine-readable JSON endpoints for Gemini / AI / script queries
    api_dir = out_path.parent / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    (api_dir / "reviews.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if exp_payload:
        (api_dir / "experiences.json").write_text(json.dumps(exp_payload, indent=2), encoding="utf-8")
    if dining_payload:
        (api_dir / "dining.json").write_text(json.dumps(dining_payload, indent=2), encoding="utf-8")

    ref_date = date.fromisoformat(generated_at)
    cutoff_7 = (ref_date - timedelta(days=7)).isoformat()
    cutoff_30 = (ref_date - timedelta(days=30)).isoformat()

    top_7d = [_compact_item(r) for r in reviews if (r.get("stars") or 0) >= 4 and (r.get("reviewDate") or "") >= cutoff_7]
    top_30d = [_compact_item(r) for r in reviews if (r.get("stars") or 0) >= 4 and (r.get("reviewDate") or "") >= cutoff_30]
    upcoming = sorted(
        [_compact_item(r) for r in reviews if (r.get("releaseDate") or "") >= generated_at and (r.get("stars") or 0) >= 4],
        key=lambda x: x["releaseDate"] or "",
    )
    uk_experiences = [e for e in experiences if e.get("isUK")]

    summary = {
        "generatedAt": generated_at,
        "lookbackDays": int(lookback_days),
        "mode": mode.lower(),
        "totalReviews": len(reviews),
        "moviesCount": sum(1 for r in reviews if r.get("type") == "Movie"),
        "tvCount": sum(1 for r in reviews if r.get("type") == "TV"),
        "fiveStarCount": sum(1 for r in reviews if r.get("stars") == 5),
        "topRatedLast7Days": top_7d[:25],
        "topRatedLast30Days": top_30d[:50],
        "upcomingTopRated": upcoming[:25],
        "ukExperiencesCount": len(uk_experiences),
        "ukExperiences": uk_experiences,
        "diningDealsCount": len(dining_deals),
        "topDiningDeals": dining_deals[:25],
    }
    (api_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build entertainment dashboard HTML.")
    parser.add_argument("--data", type=Path, default=Path("data/reviews.json"), help="Input JSON path.")
    parser.add_argument("--experiences", type=Path, default=Path("data/experiences.json"), help="Input experiences JSON path.")
    parser.add_argument("--dining", type=Path, default=Path("data/dining.json"), help="Input dining deals JSON path.")
    parser.add_argument("--out", type=Path, default=Path("dist/index.html"), help="Output HTML path.")
    args = parser.parse_args()
    out = build_dashboard(args.data, args.out, args.experiences, args.dining)
    print(f"Built dashboard at {out}")


if __name__ == "__main__":
    main()
