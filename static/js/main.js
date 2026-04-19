/* Orbin – main.js */

// ── Navbar scroll shadow ────────────────────────────────────────────────────
window.addEventListener('scroll', () => {
  document.getElementById('mainNav')?.classList.toggle('scrolled', window.scrollY > 10);
});

// ── Hamburger menu ──────────────────────────────────────────────────────────
const ham     = document.getElementById('hamburger');
const navLinks= document.getElementById('navLinks');
const overlay = document.getElementById('mobileOverlay');

ham?.addEventListener('click', () => {
  const open = ham.classList.toggle('open');
  navLinks?.classList.toggle('mobile-open', open);
  overlay?.classList.toggle('open', open);
  document.body.style.overflow = open ? 'hidden' : '';
});

overlay?.addEventListener('click', () => {
  ham?.classList.remove('open');
  navLinks?.classList.remove('mobile-open');
  overlay.classList.remove('open');
  document.body.style.overflow = '';
});

// ── Auto-dismiss flash messages ─────────────────────────────────────────────
setTimeout(() => {
  document.querySelectorAll('.flash').forEach(f => {
    f.style.animation = 'fadeOut .4s ease forwards';
    setTimeout(() => f.remove(), 400);
  });
}, 5000);

// ── Notification badge update via API ───────────────────────────────────────
async function updateNotifBadge() {
  try {
    const res  = await fetch('/api/notifications/count');
    const data = await res.json();
    const badge = document.getElementById('notifBadge');
    if (badge) {
      badge.textContent = data.count;
      badge.style.display = data.count > 0 ? 'flex' : 'none';
    }
  } catch {}
}
if (document.getElementById('notifBadge')) {
  updateNotifBadge();
  setInterval(updateNotifBadge, 60000);
}

// ── Mark notifications read on bell click ───────────────────────────────────
document.getElementById('notifBtn')?.addEventListener('click', async () => {
  await fetch('/notifications/mark-read', { method: 'POST' });
  const b = document.getElementById('notifBadge');
  if (b) b.style.display = 'none';
});
