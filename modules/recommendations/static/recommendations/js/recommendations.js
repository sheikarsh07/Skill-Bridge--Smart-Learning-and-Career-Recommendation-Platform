/* Module 3: Learning Recommendation System client script.
 * Connects directly to Flask Blueprint API routes in modules/recommendations/routes.py.
 */
(function () {
  "use strict";

  const API_BASE = "/api/recommendations";

  const banner = document.getElementById("rec-status-banner");
  const tabSkillGap = document.getElementById("tab-skill-gap");
  const tabCustom = document.getElementById("tab-custom");
  const panelSkillGap = document.getElementById("panel-skill-gap");
  const panelCustom = document.getElementById("panel-custom");

  const skillGapForm = document.getElementById("skill-gap-rec-form");
  const customForm = document.getElementById("custom-rec-form");

  const sgSummaryCard = document.getElementById("rec-skill-gap-summary");
  const sgRoleLabel = document.getElementById("sg-role-label");
  const sgCoverageText = document.getElementById("sg-coverage-text");
  const sgCoverageBar = document.getElementById("sg-coverage-bar");
  const sgMatchedChips = document.getElementById("sg-matched-chips");
  const sgMissingChips = document.getElementById("sg-missing-chips");

  const resultsGrid = document.getElementById("rec-results-grid");
  const countPill = document.getElementById("rec-count-pill");
  const resultsSubtitle = document.getElementById("rec-results-subtitle");

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showMessage(message, type) {
    if (!banner) return;
    banner.textContent = message;
    banner.className = "rec-alert rec-alert-" + (type || "success");
  }

  function hideMessage() {
    if (!banner) return;
    banner.className = "rec-alert rec-hidden";
  }

  function parseList(raw) {
    return String(raw || "")
      .split(",")
      .map(function (item) { return item.trim(); })
      .filter(Boolean);
  }

  function setSubmitting(form, isBusy) {
    const btn = form.querySelector('button[type="submit"]');
    if (!btn) return;
    btn.disabled = isBusy;
    if (isBusy) {
      if (!btn.dataset.originalLabel) btn.dataset.originalLabel = btn.textContent;
      btn.textContent = "Loading...";
    } else if (btn.dataset.originalLabel) {
      btn.textContent = btn.dataset.originalLabel;
    }
  }

  function switchTab(mode) {
    const isGap = mode === "gap";
    tabSkillGap.classList.toggle("rec-tab-active", isGap);
    tabSkillGap.setAttribute("aria-selected", String(isGap));
    panelSkillGap.classList.toggle("rec-hidden", !isGap);

    tabCustom.classList.toggle("rec-tab-active", !isGap);
    tabCustom.setAttribute("aria-selected", String(!isGap));
    panelCustom.classList.toggle("rec-hidden", isGap);
    hideMessage();
  }

  function renderChips(container, items, chipClass, emptyText) {
    if (!container) return;
    if (!items || !items.length) {
      container.innerHTML = '<span class="rec-chip rec-chip-matched">' + escapeHtml(emptyText) + "</span>";
      return;
    }
    container.innerHTML = items
      .map(function (item) {
        return '<span class="rec-chip ' + chipClass + '">' + escapeHtml(item) + "</span>";
      })
      .join("");
  }

  function renderSkillGapSummary(skillGap) {
    sgSummaryCard.classList.remove("rec-hidden");
    sgRoleLabel.textContent = skillGap.target_role;
    const pct = Number(skillGap.coverage_percentage) || 0;
    sgCoverageText.textContent = pct.toFixed(1) + "%";
    sgCoverageBar.style.width = Math.max(0, Math.min(100, pct)) + "%";
    if (sgCoverageBar.parentElement) {
      sgCoverageBar.parentElement.setAttribute("aria-valuenow", String(pct));
    }

    renderChips(sgMatchedChips, skillGap.matched_skills, "rec-chip-matched", "None yet.");
    renderChips(
      sgMissingChips,
      skillGap.missing_skills,
      "rec-chip-missing",
      "All required skills matched!"
    );
  }

  function renderRecommendations(recommendations, emptyMessage) {
    countPill.textContent = recommendations.length + " match(es)";
    if (!recommendations.length) {
      resultsGrid.innerHTML = '<div class="rec-empty">' + escapeHtml(emptyMessage) + "</div>";
      return;
    }

    resultsGrid.innerHTML = recommendations
      .map(function (rec) {
        const matchedSkills = Array.isArray(rec.matched_skills) ? rec.matched_skills : [];
        const matchedHtml = matchedSkills.length
          ? '<div class="rec-chip-list">' +
            matchedSkills
              .map(function (skill) {
                return '<span class="rec-chip rec-chip-skill">' + escapeHtml(skill) + "</span>";
              })
              .join("") +
            "</div>"
          : "";

        const linkHtml = rec.url
          ? '<a class="rec-btn rec-btn-sm rec-btn-secondary" href="' + escapeHtml(rec.url) + '" target="_blank" rel="noopener">Open Resource &rarr;</a>'
          : "";

        return (
          '<article class="rec-course-card">' +
            '<div class="rec-course-head">' +
              '<h3 class="rec-course-title">' + escapeHtml(rec.course) + "</h3>" +
              '<span class="rec-score-badge">Score ' + escapeHtml(rec.score) + "</span>" +
            "</div>" +
            '<div class="rec-meta-row">' +
              '<span class="rec-tag">' + escapeHtml(rec.category || "General") + "</span>" +
              '<span class="rec-tag rec-tag-level">' + escapeHtml(rec.level || "All Levels") + "</span>" +
              '<span class="rec-meta-text">' + escapeHtml(rec.duration || "Self-paced") + "</span>" +
            "</div>" +
            '<p class="rec-course-desc">' + escapeHtml(rec.description || "") + "</p>" +
            '<p class="rec-course-reason"><strong>Why:</strong> ' + escapeHtml(rec.reason || "") + "</p>" +
            matchedHtml +
            '<div class="rec-course-footer">' +
              '<span class="rec-provider">' + escapeHtml(rec.provider || "Skill Bridge Academy") + "</span>" +
              linkHtml +
            "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  async function postJson(url, payload) {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    let data = {};
    try {
      data = await response.json();
    } catch (_err) {
      data = {};
    }
    if (!response.ok) {
      throw new Error(data.error || ("Request failed with status " + response.status + "."));
    }
    return data;
  }

  if (tabSkillGap && tabCustom) {
    tabSkillGap.addEventListener("click", function () { switchTab("gap"); });
    tabCustom.addEventListener("click", function () { switchTab("custom"); });
  }

  if (skillGapForm) {
    skillGapForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const targetRole = skillGapForm.target_role.value.trim();
      const learnerSkills = parseList(skillGapForm.learner_skills.value);
      const interests = parseList(skillGapForm.interests.value);

      if (!targetRole) {
        showMessage("Please select a target career role.", "error");
        return;
      }

      setSubmitting(skillGapForm, true);
      try {
        const bundle = await postJson(API_BASE + "/from-skill-gap", {
          target_role: targetRole,
          learner_skills: learnerSkills,
          interests: interests,
        });
        renderSkillGapSummary(bundle.skill_gap);
        resultsSubtitle.textContent =
          "Courses prioritized to close missing skills for " + bundle.skill_gap.target_role + ".";
        renderRecommendations(
          bundle.recommendations || [],
          "All required skills are already matched! No extra courses needed."
        );
        showMessage(
          "Found " + (bundle.recommendations || []).length + " recommended course(s) for " + bundle.skill_gap.target_role + ".",
          "success"
        );
      } catch (err) {
        showMessage(err.message || "Could not generate skill-gap recommendations.", "error");
      } finally {
        setSubmitting(skillGapForm, false);
      }
    });
  }

  if (customForm) {
    customForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const skills = parseList(customForm.skills.value);
      const interests = parseList(customForm.interests.value);

      if (!skills.length && !interests.length) {
        showMessage("Enter at least one skill or interest to get recommendations.", "error");
        return;
      }

      setSubmitting(customForm, true);
      try {
        const result = await postJson(API_BASE + "/recommend", {
          skills: skills,
          interests: interests,
        });
        sgSummaryCard.classList.add("rec-hidden");
        resultsSubtitle.textContent =
          "Ranked by skill match (+2 per skill) and interest alignment (+3 per interest).";
        renderRecommendations(
          result.recommendations || [],
          "No matching courses found for those skills and interests. Try broader keywords."
        );
        showMessage(
          "Found " + (result.recommendations || []).length + " matching course(s).",
          "success"
        );
      } catch (err) {
        showMessage(err.message || "Could not generate recommendations.", "error");
      } finally {
        setSubmitting(customForm, false);
      }
    });
  }
})();
