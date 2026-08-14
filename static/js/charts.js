/**
 * charts.js — Smart Resume Analyzer
 * Handles rendering of all Chart.js visualizations on Results and Dashboard pages.
 */

window.SRACharts = (function() {

  // Global Chart.js defaults
  if (typeof Chart !== 'undefined') {
    Chart.defaults.color = '#94a3b8'; // text-dim
    Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
  }

  // Shared color tokens
  const colors = {
    primary:   '#6366f1',
    success:   '#10b981',
    warning:   '#f59e0b',
    danger:    '#ef4444',
    bg:        'rgba(255,255,255,0.06)',
    border:    'rgba(255,255,255,0.08)'
  };

  // Determine color based on score
  function getScoreColor(score) {
    if (score >= 80) return colors.success;
    if (score >= 50) return colors.warning;
    return colors.danger;
  }

  /**
   * Initialize a donut gauge chart
   */
  function createGauge(ctxId, score, colorHex) {
    const ctx = document.getElementById(ctxId);
    if (!ctx || typeof Chart === 'undefined') return null;

    const existing = Chart.getChart(ctx);
    if (existing) existing.destroy();

    score = Math.max(0, Math.min(100, Number(score) || 0));

    return new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Score', 'Remaining'],
        datasets: [{
          data: [score, 100 - score],
          backgroundColor: [colorHex || colors.primary, colors.bg],
          borderWidth: 0,
          borderRadius: 4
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
          duration: 1000,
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
    if (!ctx || typeof Chart === 'undefined') return null;

    const existing = Chart.getChart(ctx);
    if (existing) existing.destroy();

    if (typeof breakdownData === 'string') {
      try { breakdownData = JSON.parse(breakdownData); } catch (e) { breakdownData = {}; }
    }
    breakdownData = breakdownData || {};

    const skillMatch    = Math.min(100, Math.round(Number(breakdownData.skill_match || breakdownData.skillMatch || 0) * 2));
    const kwDensity     = Math.min(100, Math.round(Number(breakdownData.keyword_density || breakdownData.keywordDensity || 0) * 5));
    const completeness  = Math.min(100, Math.round(Number(breakdownData.completeness || 0) * 5));
    const formatting    = Math.min(100, Math.round(Number(breakdownData.formatting || 0) * 10));

    const data = [skillMatch, kwDensity, completeness, formatting];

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
          borderRadius: 4,
          borderSkipped: false,
          barThickness: 14,
          maxBarThickness: 16
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        layout: {
          padding: { top: 4, bottom: 4, left: 0, right: 8 }
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function(ctx) { return ' ' + ctx.raw + '%'; }
            }
          }
        },
        scales: {
          x: {
            display: false,
            min: 0,
            max: 100,
            grid: { display: false },
            border: { display: false }
          },
          y: {
            grid: { display: false },
            border: { display: false },
            ticks: {
              color: '#94a3b8',
              font: { size: 11, weight: '500' },
              padding: 6
            }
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
    if (!ctx || typeof Chart === 'undefined') return null;

    const existing = Chart.getChart(ctx);
    if (existing) existing.destroy();

    matched = Math.max(0, Number(matched) || 0);
    missing = Math.max(0, Number(missing) || 0);

    let chartData = [matched, missing];
    let bgColors = [colors.success, colors.danger];

    if (matched === 0 && missing === 0) {
      chartData = [0, 100];
      bgColors = [colors.success, colors.bg];
    }

    return new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Matched Skills', 'Missing Skills'],
        datasets: [{
          data: chartData,
          backgroundColor: bgColors,
          borderWidth: 0,
          borderRadius: 3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '78%',
        rotation: -90,
        circumference: 360,
        plugins: {
          legend: { display: false },
          tooltip: {
            enabled: !(matched === 0 && missing === 0),
            callbacks: {
              label: function(ctx) { return ' ' + ctx.label + ': ' + ctx.raw; }
            }
          }
        },
        animation: {
          animateScale: true,
          animateRotate: true,
          duration: 1000,
          easing: 'easeOutQuart'
        }
      }
    });
  }

  return {
    /**
     * Called on Results page
     */
    initResults: function(data) {
      if (!data || typeof Chart === 'undefined') return;
      createGauge('atsGauge', data.atsScore || 0, getScoreColor(data.atsScore || 0));
      createGauge('resumeGauge', data.resumeScore || 0, getScoreColor(data.resumeScore || 0));

      // Animate numbers
      ['ats-number', 'resume-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
          const target = parseInt(el.textContent, 10);
          if (isNaN(target)) return;
          let current = 0;
          const step = Math.max(1, Math.floor(target / 40));
          const timer = setInterval(() => {
            current += step;
            if (current >= target) {
              current = target;
              clearInterval(timer);
            }
            el.textContent = current;
          }, 25);
        }
      });
    },

    /**
     * Called on Dashboard page
     */
    initDashboard: function(data) {
      if (!data || typeof Chart === 'undefined') return;
      createGauge('dashAtsGauge', data.atsScore || 0, getScoreColor(data.atsScore || 0));
      createGauge('dashResumeGauge', data.resumeScore || 0, getScoreColor(data.resumeScore || 0));
      createBreakdownChart('breakdownChart', data.breakdown || {});
      createRatioChart('skillMatchChart', data.matchedCount || 0, data.missingCount || 0);
    }
  };

})();
