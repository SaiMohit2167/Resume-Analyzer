/**
 * charts.js — Smart Resume Analyzer
 * Handles rendering of all Chart.js visualizations on Results and Dashboard pages.
 */

window.SRACharts = (function() {

  // Global Chart.js defaults
  Chart.defaults.color = '#94a3b8'; // text-dim
  Chart.defaults.font.family = "'Inter', system-ui, sans-serif";

  // Shared color tokens
  const colors = {
    primary:   '#6366f1',
    success:   '#10b981',
    warning:   '#f59e0b',
    danger:    '#ef4444',
    bg:        'rgba(255,255,255,0.04)',
    border:    'rgba(255,255,255,0.08)'
  };

  /**
   * Initialize a donut gauge chart
   */
  function createGauge(ctxId, score, colorHex) {
    const ctx = document.getElementById(ctxId);
    if (!ctx) return null;

    return new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Score', 'Remaining'],
        datasets: [{
          data: [score, 100 - score],
          backgroundColor: [colorHex, colors.bg],
          borderWidth: 0,
          borderRadius: [10, 0]
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '80%',
        rotation: -90,
        circumference: 360,
        plugins: {
          legend: { display: false },
          tooltip: { enabled: false }
        },
        animation: {
          animateScale: true,
          animateRotate: true,
          duration: 1500,
          easing: 'easeOutQuart'
        }
      }
    });
  }

  /**
   * Initialize the breakdown bar chart (Dashboard)
   */
  function createBreakdownChart(ctxId, breakdownData) {
    const ctx = document.getElementById(ctxId);
    if (!ctx || !breakdownData) return null;

    // Normalize out of 100% for display
    const data = [
      (breakdownData.skill_match || 0) * 2,       // max 50 -> 100
      (breakdownData.keyword_density || 0) * 5,   // max 20 -> 100
      (breakdownData.completeness || 0) * 5,      // max 20 -> 100
      (breakdownData.formatting || 0) * 10        // max 10 -> 100
    ];

    return new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Skills', 'Keywords', 'Sections', 'Format'],
        datasets: [{
          data: data,
          backgroundColor: [
            colors.primary,
            colors.success,
            colors.warning,
            colors.danger
          ],
          borderWidth: 0,
          borderRadius: 4,
          barPercentage: 0.6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y', // Horizontal bar
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function(ctx) { return ctx.raw + '%'; }
            }
          }
        },
        scales: {
          x: {
            display: false, max: 100,
            grid: { display: false }
          },
          y: {
            grid: { display: false, drawBorder: false },
            ticks: { font: { size: 10 } }
          }
        }
      }
    });
  }

  /**
   * Initialize the Skill Match ratio donut (Dashboard)
   */
  function createRatioChart(ctxId, matched, missing) {
    const ctx = document.getElementById(ctxId);
    if (!ctx) return null;

    if (matched === 0 && missing === 0) {
      matched = 1; missing = 0; // Prevent empty chart error
    }

    return new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Matched', 'Missing'],
        datasets: [{
          data: [matched, missing],
          backgroundColor: [colors.success, colors.danger],
          borderWidth: 2,
          borderColor: '#0f1424',
          hoverOffset: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '70%',
        plugins: {
          legend: { display: false }
        }
      }
    });
  }

  // Determine color based on score
  function getScoreColor(score) {
    if (score >= 80) return colors.success;
    if (score >= 50) return colors.warning;
    return colors.danger;
  }

  return {
    /**
     * Called on Results page
     */
    initResults: function(data) {
      if (!data) return;
      createGauge('atsGauge', data.atsScore || 0, getScoreColor(data.atsScore || 0));
      createGauge('resumeGauge', data.resumeScore || 0, getScoreColor(data.resumeScore || 0));

      // Animate numbers
      ['ats-number', 'resume-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
          const target = parseInt(el.textContent, 10);
          let current = 0;
          const step = Math.max(1, Math.floor(target / 40));
          const timer = setInterval(() => {
            current += step;
            if (current >= target) {
              current = target;
              clearInterval(timer);
            }
            el.textContent = current;
          }, 30);
        }
      });
    },

    /**
     * Called on Dashboard page
     */
    initDashboard: function(data) {
      if (!data) return;
      createGauge('dashAtsGauge', data.atsScore || 0, getScoreColor(data.atsScore || 0));
      createGauge('dashResumeGauge', data.resumeScore || 0, getScoreColor(data.resumeScore || 0));
      createBreakdownChart('breakdownChart', data.breakdown || {});
      createRatioChart('skillMatchChart', data.matchedCount || 0, data.missingCount || 0);
    }
  };

})();
