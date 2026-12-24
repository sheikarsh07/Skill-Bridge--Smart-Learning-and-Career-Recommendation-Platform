/**
 * Directory & Registration page logic (index.html).
 * Connects directly to /api/careers and /api/learners.
 */

(function () {
  "use strict";

  const SB = window.SkillBridge;

  const state = {
    learners: [],
    options: {
      target_careers: [],
      education_levels: [],
      years_of_study: [],
    },
  };

  // Elements
  const countBadge = document.getElementById("learner-count-badge");
  const searchInput = document.getElementById("search-input");
  const careerFilter = document.getElementById("career-filter");
  const loadingEl = document.getElementById("directory-loading");
  const errorEl = document.getElementById("directory-error");
  const emptyEl = document.getElementById("directory-empty");
  const emptyTitle = document.getElementById("empty-state-title");
  const emptyText = document.getElementById("empty-state-text");
  const listEl = document.getElementById("learner-list");

  const registerForm = document.getElementById("register-form");
  const registerAlert = document.getElementById("register-alert");
  const registerSubmit = document.getElementById("register-submit");
  const regCareerSelect = document.getElementById("reg-target-career");
  const regEducationSelect = document.getElementById("reg-education");
  const regYearSelect = document.getElementById("reg-year");

  function handleUrlNotice() {
    const params = new URLSearchParams(window.location.search);
    if (params.get("deleted") === "1") {
      SB.showToast("Learner profile deleted successfully.", "success");
      window.history.replaceState({}, "", window.location.pathname);
    }
  }

  function renderLearnerRow(learner) {
    const li = document.createElement("li");
    li.className = "learner-item";

    const left = document.createElement("div");
    left.className = "learner-item-left";

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = SB.getInitials(learner.full_name);

    const info = document.createElement("div");
    info.className = "learner-info";

    const nameRow = document.createElement("div");
    nameRow.className = "learner-name-row";

    const nameEl = document.createElement("span");
    nameEl.className = "learner-name";
    nameEl.textContent = learner.full_name;

    const badge = document.createElement("span");
    badge.className = "career-badge";
    badge.textContent = learner.target_career;

    nameRow.appendChild(nameEl);
    nameRow.appendChild(badge);

    const emailEl = document.createElement("p");
    emailEl.className = "learner-email";
    emailEl.textContent = learner.institution
      ? `${learner.email} · ${learner.institution}`
      : learner.email;

    const stats = document.createElement("div");
    stats.className = "learner-stats";

    const skillStat = document.createElement("span");
    skillStat.textContent = `${learner.skill_count} ${learner.skill_count === 1 ? "skill" : "skills"}`;

    const courseStat = document.createElement("span");
    courseStat.textContent = `${learner.course_count} ${learner.course_count === 1 ? "course" : "courses"}`;

    const updatedStat = document.createElement("span");
    updatedStat.textContent = `Updated ${SB.formatDateTime(learner.updated_at)}`;

    stats.appendChild(skillStat);
    stats.appendChild(courseStat);
    stats.appendChild(updatedStat);

    info.appendChild(nameRow);
    info.appendChild(emailEl);
    info.appendChild(stats);

    left.appendChild(avatar);
    left.appendChild(info);

    const openLink = document.createElement("a");
    openLink.href = `/learners/${encodeURIComponent(learner.id)}`;
    openLink.className = "btn btn-secondary btn-sm";
    openLink.textContent = "Open Profile";

    li.appendChild(left);
    li.appendChild(openLink);
    return li;
  }

  function renderDirectory() {
    const query = (searchInput.value || "").trim().toLowerCase();
    const selectedCareer = careerFilter.value;

    const filtered = state.learners.filter((learner) => {
      if (selectedCareer && learner.target_career !== selectedCareer) {
        return false;
      }
      if (!query) return true;
      const haystack = [
        learner.full_name,
        learner.email,
        learner.institution || "",
        learner.target_career,
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(query);
    });

    countBadge.textContent = String(state.learners.length);
    listEl.textContent = "";

    if (filtered.length === 0) {
      listEl.classList.add("hidden");
      emptyEl.classList.remove("hidden");

      if (state.learners.length === 0) {
        emptyTitle.textContent = "No learner profiles yet";
        emptyText.textContent =
          "Use the registration form to add the first student profile to the database.";
      } else {
        emptyTitle.textContent = "No matching profiles";
        emptyText.textContent =
          "Try clearing your search term or selecting a different career filter.";
      }
      return;
    }

    emptyEl.classList.add("hidden");
    listEl.classList.remove("hidden");
    filtered.forEach((learner) => {
      listEl.appendChild(renderLearnerRow(learner));
    });
  }

  async function loadInitialData() {
    loadingEl.classList.remove("hidden");
    errorEl.classList.add("hidden");
    emptyEl.classList.add("hidden");
    listEl.classList.add("hidden");

    try {
      const [optionsRes, learnersRes] = await Promise.all([
        SB.apiRequest("/api/careers"),
        SB.apiRequest("/api/learners"),
      ]);

      state.options = optionsRes.data || {};
      state.learners = learnersRes.data || [];

      SB.populateSelect(careerFilter, state.options.target_careers, "All Careers");
      SB.populateSelect(regCareerSelect, state.options.target_careers, "Select career...");
      SB.populateSelect(regEducationSelect, state.options.education_levels, "Select level...");
      SB.populateSelect(regYearSelect, state.options.years_of_study, "Select year...");

      renderDirectory();
    } catch (err) {
      errorEl.textContent = err.message || "Failed to load learner profiles.";
      errorEl.classList.remove("hidden");
    } finally {
      loadingEl.classList.add("hidden");
    }
  }

  function validateRegistrationClient(payload) {
    const errors = {};
    if (!payload.full_name || payload.full_name.length < 2) {
      errors.full_name = "Student name must be at least 2 characters.";
    }
    if (!payload.email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(payload.email)) {
      errors.email = "Please enter a valid email address.";
    }
    if (!payload.target_career) {
      errors.target_career = "Please select a target career.";
    }
    return errors;
  }

  async function handleRegisterSubmit(event) {
    event.preventDefault();
    SB.clearFormErrors(registerForm, registerAlert);

    const payload = {
      full_name: registerForm.full_name.value.trim(),
      email: registerForm.email.value.trim(),
      phone: registerForm.phone.value.trim() || null,
      education_level: registerForm.education_level.value || null,
      institution: registerForm.institution.value.trim() || null,
      year_of_study: registerForm.year_of_study.value || null,
      target_career: registerForm.target_career.value,
    };

    const clientErrors = validateRegistrationClient(payload);
    if (Object.keys(clientErrors).length > 0) {
      SB.showFormErrors(registerForm, registerAlert, "Please fix the errors below.", clientErrors);
      return;
    }

    SB.setButtonLoading(registerSubmit, true, "Creating Profile...", "Create Learner Profile");
    try {
      const res = await SB.apiRequest("/api/learners", {
        method: "POST",
        body: payload,
      });
      const createdId = res.data.id;
      window.location.href = `/learners/${encodeURIComponent(createdId)}?created=1`;
    } catch (err) {
      SB.showFormErrors(registerForm, registerAlert, err.message, err.fieldErrors);
      SB.setButtonLoading(registerSubmit, false, "Creating Profile...", "Create Learner Profile");
    }
  }

  searchInput.addEventListener("input", renderDirectory);
  careerFilter.addEventListener("change", renderDirectory);
  registerForm.addEventListener("submit", handleRegisterSubmit);

  handleUrlNotice();
  loadInitialData();
})();
