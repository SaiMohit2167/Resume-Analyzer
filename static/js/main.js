/**
 * main.js — Smart Resume Analyzer
 * Handles: drag-and-drop upload, form validation, micro-animations,
 * and client-side persistent storage synchronization.
 */

// ── Persistent Storage & Sync Manager ────────────────────────────────────────
window.SRAStorage = (function () {
  const STORAGE_KEY = 'sra_analyses_v1';

  // Pages where background sync is meaningful
  const SYNC_PAGES = ['/history', '/dashboard', '/results'];
  function _onSyncPage() {
    const p = window.location.pathname;
    return SYNC_PAGES.some(s => p === s || p.startsWith(s + '/'));
  }

  function getAll() {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      return data ? JSON.parse(data) : [];
    } catch (e) {
      console.warn('Could not read from localStorage:', e);
      return [];
    }
  }

  function saveAll(list) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    } catch (e) {
      console.warn('Could not write to localStorage:', e);
    }
  }

  function saveAnalysis(record) {
    if (!record || !record.id) return;
    const list = getAll();
    const idx = list.findIndex(item => item.id === record.id || item.id === parseInt(record.id, 10));
    if (idx >= 0) {
      list[idx] = Object.assign({}, list[idx], record);
    } else {
      list.unshift(record);
    }
    saveAll(list);
    // Background sync to ensure server is in sync
    syncWithServer();
  }

  function getAnalysisById(id) {
    const numericId = parseInt(id, 10);
    const list = getAll();
    return list.find(item => item.id === numericId || item.id === id) || null;
  }

  function deleteAnalysis(id) {
    const numericId = parseInt(id, 10);
    const list = getAll().filter(item => item.id !== numericId && item.id !== id);
    saveAll(list);
  }

  function clearAll() {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) {}
  }

  async function syncWithServer() {
    const localList = getAll();
    if (!localList || localList.length === 0) {
      // Initialize local storage from server if empty
      try {
        const res = await fetch('/api/analyses');
        if (res.ok) {
          const data = await res.json();
          if (data && data.analyses && data.analyses.length > 0) {
            saveAll(data.analyses);
          }
        }
      } catch (e) {}
      return;
    }

    try {
      const res = await fetch('/api/sync', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyses: localList })
      });
      if (res.ok) {
        const result = await res.json();
        if (result && result.analyses && result.analyses.length > 0) {
          saveAll(result.analyses);
        }
        return result;
      }
    } catch (e) {
      console.warn('Background sync failed:', e);
    }
  }

  // Only run automatic background sync on pages that need it
  if (typeof window !== 'undefined' && _onSyncPage()) {
    setTimeout(syncWithServer, 200);
  }

  return {
    getAll,
    saveAnalysis,
    getAnalysisById,
    deleteAnalysis,
    clearAll,
    syncWithServer
  };
})();

document.addEventListener('DOMContentLoaded', function () {

  // ── Drag & Drop Upload Zone ──────────────────────────────────────────────
  const dropZone     = document.getElementById('drop-zone');
  const resumeInput  = document.getElementById('resume-input');
  const selectedInfo = document.getElementById('file-selected-info');
  const dropInner    = dropZone && dropZone.querySelector('.drop-zone-inner');
  const clearBtn     = document.getElementById('clear-file');
  const analyzeBtn   = document.getElementById('analyze-btn');
  const uploadForm   = document.getElementById('upload-form');

  if (dropZone && resumeInput) {

    // Keyboard accessibility for the drop zone div
    dropZone.setAttribute('role', 'button');
    dropZone.setAttribute('tabindex', '0');
    dropZone.setAttribute('aria-label', 'Upload resume — click or drag and drop a PDF or DOCX file');
    dropZone.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        resumeInput.click();
      }
    });

    // Prevent default browser drag behaviors on the page
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(evt => {
      document.addEventListener(evt, e => e.preventDefault(), false);
    });

    // Highlight on drag-over
    ['dragenter', 'dragover'].forEach(evt => {
      dropZone.addEventListener(evt, () => dropZone.classList.add('drag-over'));
    });
    ['dragleave', 'drop'].forEach(evt => {
      dropZone.addEventListener(evt, () => dropZone.classList.remove('drag-over'));
    });

    // Drop handler
    dropZone.addEventListener('drop', function (e) {
      const file = e.dataTransfer.files[0];
      if (file) handleFileSelect(file);
    });

    // Click-to-browse handler (on drop zone div itself, not just the hidden input)
    dropZone.addEventListener('click', function (e) {
      // Don't trigger if the click came from the clear button or the input itself
      if (e.target === resumeInput) return;
      if (clearBtn && clearBtn.contains(e.target)) return;
      resumeInput.click();
    });

    // Click-to-browse handler
    resumeInput.addEventListener('change', function () {
      if (this.files[0]) handleFileSelect(this.files[0]);
    });

    // Clear file selection
    if (clearBtn) {
      clearBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        resumeInput.value = '';
        if (selectedInfo) selectedInfo.classList.add('d-none');
        if (dropInner)    dropInner.classList.remove('d-none');
      });
    }
  }

  function handleFileSelect(file) {
    const allowed = ['application/pdf',
                     'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
    const ext = file.name.split('.').pop().toLowerCase();

    if (!['pdf', 'docx'].includes(ext)) {
      showToast('Invalid file type. Please upload a PDF or DOCX file.', 'danger');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      showToast('File too large. Maximum allowed size is 5 MB.', 'danger');
      return;
    }

    // Transfer file to the actual input element
    const dt = new DataTransfer();
    dt.items.add(file);
    resumeInput.files = dt.files;

    // Show selected file info
    const nameEl = document.getElementById('selected-filename');
    const sizeEl = document.getElementById('selected-filesize');
    if (nameEl) nameEl.textContent = file.name;
    if (sizeEl) sizeEl.textContent = formatBytes(file.size);

    if (selectedInfo) selectedInfo.classList.remove('d-none');
    if (dropInner)    dropInner.classList.add('d-none');
  }

  // ── Form Submit — Show Loading State ────────────────────────────────────
  if (uploadForm && analyzeBtn) {
    uploadForm.addEventListener('submit', function (e) {
      const file    = resumeInput && resumeInput.files[0];
      const jobRole = document.getElementById('job_role');

      if (!file) {
        e.preventDefault();
        showToast('Please select a resume file before submitting.', 'danger');
        return;
      }
      if (jobRole && !jobRole.value) {
        e.preventDefault();
        showToast('Please select a target job role.', 'danger');
        return;
      }

      // Switch to loading state
      const btnText    = analyzeBtn.querySelector('.btn-text');
      const btnLoading = analyzeBtn.querySelector('.btn-loading');
      if (btnText)    btnText.classList.add('d-none');
      if (btnLoading) btnLoading.classList.remove('d-none');
      analyzeBtn.disabled = true;
    });
  }

  // ── Animate Cards on Scroll ──────────────────────────────────────────────
  const animEls = document.querySelectorAll('.animate-fade-up');
  if ('IntersectionObserver' in window && animEls.length) {
    const observer = new IntersectionObserver(
      entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            entry.target.style.animationPlayState = 'running';
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1 }
    );
    animEls.forEach(el => {
      el.style.animationPlayState = 'paused';
      observer.observe(el);
    });
  }

  // ── Auto-dismiss Flash Alerts ────────────────────────────────────────────
  const alerts = document.querySelectorAll('.sra-alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert && bsAlert.close();
    }, 6000);
  });

  // ── Utility: Format bytes ────────────────────────────────────────────────
  function formatBytes(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  }

  // ── Utility: Toast notification ──────────────────────────────────────────
  function showToast(message, type) {
    type = type || 'info';
    const container = document.getElementById('flash-container')
                   || document.querySelector('.container.mt-3');
    if (!container) return;

    const iconMap = { success: 'check-circle', danger: 'x-circle', warning: 'exclamation-triangle' };
    const iconName = iconMap[type] || 'info-circle';

    const div = document.createElement('div');
    div.className = `alert alert-${type} alert-dismissible fade show sra-alert`;
    div.setAttribute('role', 'alert');

    const icon = document.createElement('i');
    icon.className = `bi bi-${iconName} me-2`;
    div.appendChild(icon);

    // Use textContent so any HTML/JS in `message` is never executed
    div.appendChild(document.createTextNode(message));

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'btn-close';
    closeBtn.setAttribute('data-bs-dismiss', 'alert');
    closeBtn.setAttribute('aria-label', 'Close');
    div.appendChild(closeBtn);

    container.prepend(div);

    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(div);
      bsAlert && bsAlert.close();
    }, 5000);
  }

});
