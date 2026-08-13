/**
 * main.js — Smart Resume Analyzer
 * Handles: drag-and-drop upload, form validation, micro-animations
 */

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

    const div = document.createElement('div');
    div.className = `alert alert-${type} alert-dismissible fade show sra-alert`;
    div.innerHTML = `
      <i class="bi bi-${type === 'success' ? 'check-circle' : type === 'danger' ? 'x-circle' : 'info-circle'} me-2"></i>
      ${message}
      <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    container.prepend(div);

    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(div);
      bsAlert && bsAlert.close();
    }, 5000);
  }

});
