/**
 * Learner Profile Dashboard logic (profile.html).
 * Manages viewing, editing, deleting, skills CRUD, and completed courses CRUD.
 */

(function () {
  "use strict";

  const SB = window.SkillBridge;
  const rootEl = document.getElementById("profile-root");
  const learnerId = rootEl ? rootEl.dataset.learnerId : "";

  const state = {
    profile: null,
    options: {
      target_careers: [],
      education_levels: [],
      years_of_study: [],
      suggested_skills: [],
    },
  };

  // Layout states
  const loadingEl = document.getElementById("profile-loading");
  const errorCard = document.getElementById("profile-error");
  const errorTitle = document.getElementById("profile-error-title");
  const errorText = document.getElementById("profile-error-text");
  const contentEl = document.getElementById("profile-content");
  const apiJsonLink = document.getElementById("api-json-link");

  // Header & stats
  const avatarEl = document.getElementById("profile-avatar");
  const nameEl = document.getElementById("profile-name");
  const careerBadgeEl = document.getElementById("profile-career-badge");
  const emailEl = document.getElementById("profile-email");
  const metaEl = document.getElementById("profile-meta");
  const statCareerEl = document.getElementById("stat-career");
  const statSkillsEl = document.getElementById("stat-skills");
  const statCoursesEl = document.getElementById("stat-courses");
  const statUpdatedEl = document.getElementById("stat-updated");
  const linkSkillGap = document.getElementById("link-skill-gap");
  const linkRecommendations = document.getElementById("link-recommendations");
  const linkProgress = document.getElementById("link-progress");

  // Skills elements
  const skillsCountBadge = document.getElementById("skills-count-badge");
  const skillForm = document.getElementById("skill-form");
  const skillInput = document.getElementById("skill-input");
  const skillSubmit = document.getElementById("skill-submit");
  const skillError = document.getElementById("skill-error");
  const skillsEmpty = document.getElementById("skills-empty");
  const skillsList = document.getElementById("skills-list");
  const suggestedSkillsEl = document.getElementById("suggested-skills");

  // Courses elements
  const coursesCountBadge = document.getElementById("courses-count-badge");
  const courseForm = document.getElementById("course-form");
  const courseAlert = document.getElementById("course-alert");
  const courseSubmit = document.getElementById("course-submit");
  const coursesEmpty = document.getElementById("courses-empty");
  const coursesList = document.getElementById("courses-list");

  // Edit modal elements
  const editBtn = document.getElementById("edit-profile-btn");
  const editModal = document.getElementById("edit-modal");
  const editCloseBtn = document.getElementById("edit-modal-close");
  const editCancelBtn = document.getElementById("edit-cancel-btn");
  const editForm = document.getElementById("edit-form");
  const editAlert = document.getElementById("edit-alert");
  const editSaveBtn = document.getElementById("edit-save-btn");

  // Delete modal elements
  const deleteBtn = document.getElementById("delete-profile-btn");
  const deleteModal = document.getElementById("delete-modal");
  const deleteCloseBtn = document.getElementById("delete-modal-close");
  const deleteCancelBtn = document.getElementById("delete-cancel-btn");
  const deleteConfirmBtn = document.getElementById("delete-confirm-btn");
  const deleteLearnerName = document.getElementById("delete-learner-name");
  const deleteAlert = document.getElementById("delete-alert");

  function handleUrlNotice() {
    const params = new URLSearchParams(window.location.search);
    if (params.get("created") === "1") {
      SB.showToast(
        "Learner profile created! You can now add skills and completed courses.",
        "success"
      );
      window.history.replaceState({}, "", window.location.pathname);
    }
  }

  function showSkillError(message) {
    if (!message) {
      skillError.textContent = "";
      skillError.classList.add("hidden");
      skillInput.classList.remove("input-invalid");
      return;
    }
    skillError.textContent = message;
    skillError.classList.remove("hidden");
    skillInput.classList.add("input-invalid");
  }

  function renderMetaItem(label, value) {
    const item = document.createElement("span");
    item.className = "profile-meta-item";
    const strong = document.createElement("strong");
    strong.textContent = `${label}:`;
    item.appendChild(strong);
    item.appendChild(document.createTextNode(` ${value}`));
    return item;
  }

  function renderHeader() {
    const p = state.profile;
    document.title = `${p.full_name} — SkillBridge`;
    avatarEl.textContent = SB.getInitials(p.full_name);
    nameEl.textContent = p.full_name;
    careerBadgeEl.textContent = p.target_career;
    emailEl.textContent = p.email;

    metaEl.textContent = "";
    if (p.phone) metaEl.appendChild(renderMetaItem("Phone", p.phone));
    if (p.education_level) metaEl.appendChild(renderMetaItem("Education", p.education_level));
    if (p.institution) metaEl.appendChild(renderMetaItem("Institution", p.institution));
    if (p.year_of_study) metaEl.appendChild(renderMetaItem("Year", p.year_of_study));
    if (!p.phone && !p.education_level && !p.institution && !p.year_of_study) {
      const hint = document.createElement("span");
      hint.className = "profile-meta-item";
      hint.textContent = "Click Edit Profile to add phone or academic details.";
      metaEl.appendChild(hint);
    }

    statCareerEl.textContent = p.target_career;
    statSkillsEl.textContent = String(p.skills.length);
    statCoursesEl.textContent = String(p.completed_courses.length);
    statUpdatedEl.textContent = SB.formatDateTime(p.updated_at);

    apiJsonLink.href = `/api/learners/${encodeURIComponent(p.id)}`;
    apiJsonLink.classList.remove("hidden");
  }

  function renderSkills() {
    const skills = state.profile.skills || [];
    skillsCountBadge.textContent = String(skills.length);
    statSkillsEl.textContent = String(skills.length);
    skillsList.textContent = "";

    if (skills.length === 0) {
      skillsEmpty.classList.remove("hidden");
      skillsList.classList.add("hidden");
    } else {
      skillsEmpty.classList.add("hidden");
      skillsList.classList.remove("hidden");

      skills.forEach((skill) => {
        const li = document.createElement("li");
        li.className = "skill-chip";

        const label = document.createElement("span");
        label.textContent = skill.skill_name;

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "chip-remove";
        removeBtn.setAttribute("aria-label", `Remove ${skill.skill_name}`);
        removeBtn.textContent = "×";
        removeBtn.addEventListener("click", () => handleRemoveSkill(skill, removeBtn));

        li.appendChild(label);
        li.appendChild(removeBtn);
        skillsList.appendChild(li);
      });
    }

    renderSuggestedSkills();
  }

  function renderSuggestedSkills() {
    const existingLower = new Set(
      (state.profile.skills || []).map((s) => s.skill_name.toLowerCase())
    );
    suggestedSkillsEl.textContent = "";

    (state.options.suggested_skills || []).forEach((skillName) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "suggestion-btn";
      const alreadyAdded = existingLower.has(skillName.toLowerCase());
      btn.disabled = alreadyAdded;
      btn.textContent = alreadyAdded ? `✓ ${skillName}` : `+ ${skillName}`;
      btn.addEventListener("click", () => addSkillByName(skillName, btn));
      suggestedSkillsEl.appendChild(btn);
    });
  }

  function renderCourses() {
    const courses = state.profile.completed_courses || [];
    coursesCountBadge.textContent = String(courses.length);
    statCoursesEl.textContent = String(courses.length);
    coursesList.textContent = "";

    if (courses.length === 0) {
      coursesEmpty.classList.remove("hidden");
      coursesList.classList.add("hidden");
      return;
    }

    coursesEmpty.classList.add("hidden");
    coursesList.classList.remove("hidden");

    courses.forEach((course) => {
      const li = document.createElement("li");
      li.className = "course-item";

      const main = document.createElement("div");
      main.className = "course-main";

      const title = document.createElement("div");
      title.className = "course-title";
      title.textContent = course.course_name;

      main.appendChild(title);

      const metaParts = [];
      if (course.provider) metaParts.push(course.provider);
      if (course.completed_on) {
        metaParts.push(`Completed ${SB.formatCourseMonth(course.completed_on)}`);
      }
      if (metaParts.length > 0) {
        const meta = document.createElement("div");
        meta.className = "course-meta";
        meta.textContent = metaParts.join(" · ");
        main.appendChild(meta);
      }

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn btn-ghost-danger";
      removeBtn.textContent = "Remove";
      removeBtn.setAttribute("aria-label", `Remove course ${course.course_name}`);
      removeBtn.addEventListener("click", () => handleRemoveCourse(course, removeBtn));

      li.appendChild(main);
      li.appendChild(removeBtn);
      coursesList.appendChild(li);
    });
  }

  function updateModuleLinks() {
    const p = state.profile;
    if (!p) return;

    const studentCode = `STU-${p.id}`;
    const skillNames = (p.skills || []).map((s) => s.skill_name).join(",");

    const gapParams = new URLSearchParams({
      role: p.target_career,
      skills: skillNames,
      student_id: studentCode,
    });
    const recParams = new URLSearchParams({
      role: p.target_career,
      skills: skillNames,
      student_id: studentCode,
    });
    const progressParams = new URLSearchParams({
      student_id: studentCode,
    });

    if (linkSkillGap) linkSkillGap.href = `/skill-gap?${gapParams.toString()}`;
    if (linkRecommendations) linkRecommendations.href = `/recommendations?${recParams.toString()}`;
    if (linkProgress) linkProgress.href = `/progress-reports?${progressParams.toString()}`;
  }

  function renderAll() {
    renderHeader();
    renderSkills();
    renderCourses();
    updateModuleLinks();
  }

  async function refreshTimestamp() {
    statUpdatedEl.textContent = SB.formatDateTime(new Date().toISOString());
  }

  async function loadProfilePage() {
    loadingEl.classList.remove("hidden");
    errorCard.classList.add("hidden");
    contentEl.classList.add("hidden");

    try {
      const [optionsRes, profileRes] = await Promise.all([
        SB.apiRequest("/api/careers"),
        SB.apiRequest(`/api/learners/${encodeURIComponent(learnerId)}`),
      ]);

      state.options = optionsRes.data || {};
      state.profile = profileRes.data;

      renderAll();
      contentEl.classList.remove("hidden");
    } catch (err) {
      errorTitle.textContent =
        err.status === 404 ? "Learner profile not found" : "Could not load profile";
      errorText.textContent = err.message;
      errorCard.classList.remove("hidden");
    } finally {
      loadingEl.classList.add("hidden");
    }
  }

  // ---------- Skills Actions ----------

  async function addSkillByName(rawName, triggerBtn) {
    showSkillError("");
    const skillName = rawName.trim();
    if (!skillName) {
      showSkillError("Please enter a skill name.");
      skillInput.focus();
      return;
    }

    const exists = (state.profile.skills || []).some(
      (s) => s.skill_name.toLowerCase() === skillName.toLowerCase()
    );
    if (exists) {
      showSkillError(`"${skillName}" is already on this profile.`);
      return;
    }

    if (triggerBtn) triggerBtn.disabled = true;
    SB.setButtonLoading(skillSubmit, true, "Adding...", "Add Skill");
    try {
      const res = await SB.apiRequest(`/api/learners/${encodeURIComponent(learnerId)}/skills`, {
        method: "POST",
        body: { skill_name: skillName },
      });
      state.profile.skills.push(res.data);
      state.profile.skills.sort((a, b) => a.skill_name.localeCompare(b.skill_name));
      skillInput.value = "";
      renderSkills();
      updateModuleLinks();
      refreshTimestamp();
      SB.showToast(`Added skill "${res.data.skill_name}".`, "success");
    } catch (err) {
      const msg = (err.fieldErrors && err.fieldErrors.skill_name) || err.message;
      showSkillError(msg);
      if (triggerBtn) triggerBtn.disabled = false;
    } finally {
      SB.setButtonLoading(skillSubmit, false, "Adding...", "Add Skill");
    }
  }

  function handleSkillSubmit(event) {
    event.preventDefault();
    addSkillByName(skillInput.value);
  }

  async function handleRemoveSkill(skill, buttonEl) {
    buttonEl.disabled = true;
    try {
      await SB.apiRequest(
        `/api/learners/${encodeURIComponent(learnerId)}/skills/${encodeURIComponent(skill.id)}`,
        { method: "DELETE" }
      );
      state.profile.skills = state.profile.skills.filter((s) => s.id !== skill.id);
      renderSkills();
      updateModuleLinks();
      refreshTimestamp();
      SB.showToast(`Removed skill "${skill.skill_name}".`, "success");
    } catch (err) {
      buttonEl.disabled = false;
      SB.showToast(err.message, "error");
    }
  }

  // ---------- Courses Actions ----------

  async function handleCourseSubmit(event) {
    event.preventDefault();
    SB.clearFormErrors(courseForm, courseAlert);

    const payload = {
      course_name: courseForm.course_name.value.trim(),
      provider: courseForm.provider.value.trim() || null,
      completed_on: courseForm.completed_on.value || null,
    };

    if (!payload.course_name || payload.course_name.length < 2) {
      SB.showFormErrors(courseForm, courseAlert, "Validation failed.", {
        course_name: "Course name must be at least 2 characters.",
      });
      return;
    }

    SB.setButtonLoading(courseSubmit, true, "Adding...", "Add Course");
    try {
      const res = await SB.apiRequest(`/api/learners/${encodeURIComponent(learnerId)}/courses`, {
        method: "POST",
        body: payload,
      });
      state.profile.completed_courses.unshift(res.data);
      courseForm.reset();
      renderCourses();
      refreshTimestamp();
      SB.showToast(`Added course "${res.data.course_name}".`, "success");
    } catch (err) {
      SB.showFormErrors(courseForm, courseAlert, err.message, err.fieldErrors);
    } finally {
      SB.setButtonLoading(courseSubmit, false, "Adding...", "Add Course");
    }
  }

  async function handleRemoveCourse(course, buttonEl) {
    buttonEl.disabled = true;
    buttonEl.textContent = "Removing...";
    try {
      await SB.apiRequest(
        `/api/learners/${encodeURIComponent(learnerId)}/courses/${encodeURIComponent(course.id)}`,
        { method: "DELETE" }
      );
      state.profile.completed_courses = state.profile.completed_courses.filter(
        (c) => c.id !== course.id
      );
      renderCourses();
      refreshTimestamp();
      SB.showToast(`Removed course "${course.course_name}".`, "success");
    } catch (err) {
      buttonEl.disabled = false;
      buttonEl.textContent = "Remove";
      SB.showToast(err.message, "error");
    }
  }

  // ---------- Edit Profile Modal ----------

  function openEditModal() {
    const p = state.profile;
    SB.clearFormErrors(editForm, editAlert);

    SB.populateSelect(
      document.getElementById("edit-target-career"),
      state.options.target_careers,
      "Select career...",
      p.target_career
    );
    SB.populateSelect(
      document.getElementById("edit-education"),
      state.options.education_levels,
      "Select level...",
      p.education_level || ""
    );
    SB.populateSelect(
      document.getElementById("edit-year"),
      state.options.years_of_study,
      "Select year...",
      p.year_of_study || ""
    );

    editForm.full_name.value = p.full_name || "";
    editForm.email.value = p.email || "";
    editForm.phone.value = p.phone || "";
    editForm.institution.value = p.institution || "";

    editModal.classList.remove("hidden");
    editForm.full_name.focus();
  }

  function closeEditModal() {
    editModal.classList.add("hidden");
  }

  async function handleEditSubmit(event) {
    event.preventDefault();
    SB.clearFormErrors(editForm, editAlert);

    const payload = {
      full_name: editForm.full_name.value.trim(),
      email: editForm.email.value.trim(),
      phone: editForm.phone.value.trim() || null,
      education_level: editForm.education_level.value || null,
      institution: editForm.institution.value.trim() || null,
      year_of_study: editForm.year_of_study.value || null,
      target_career: editForm.target_career.value,
    };

    SB.setButtonLoading(editSaveBtn, true, "Saving...", "Save Changes");
    try {
      const res = await SB.apiRequest(`/api/learners/${encodeURIComponent(learnerId)}`, {
        method: "PUT",
        body: payload,
      });
      state.profile = res.data;
      renderAll();
      closeEditModal();
      SB.showToast("Learner profile updated successfully.", "success");
    } catch (err) {
      SB.showFormErrors(editForm, editAlert, err.message, err.fieldErrors);
    } finally {
      SB.setButtonLoading(editSaveBtn, false, "Saving...", "Save Changes");
    }
  }

  // ---------- Delete Confirmation Modal ----------

  function openDeleteModal() {
    deleteLearnerName.textContent = state.profile.full_name;
    deleteAlert.textContent = "";
    deleteAlert.classList.add("hidden");
    deleteModal.classList.remove("hidden");
    deleteCancelBtn.focus();
  }

  function closeDeleteModal() {
    deleteModal.classList.add("hidden");
  }

  async function handleDeleteConfirm() {
    deleteAlert.classList.add("hidden");
    SB.setButtonLoading(deleteConfirmBtn, true, "Deleting...", "Delete Profile");
    try {
      await SB.apiRequest(`/api/learners/${encodeURIComponent(learnerId)}`, {
        method: "DELETE",
      });
      window.location.href = "/?deleted=1";
    } catch (err) {
      deleteAlert.textContent = err.message;
      deleteAlert.classList.remove("hidden");
      SB.setButtonLoading(deleteConfirmBtn, false, "Deleting...", "Delete Profile");
    }
  }

  // ---------- Event Bindings ----------

  skillForm.addEventListener("submit", handleSkillSubmit);
  skillInput.addEventListener("input", () => showSkillError(""));
  courseForm.addEventListener("submit", handleCourseSubmit);

  editBtn.addEventListener("click", openEditModal);
  editCloseBtn.addEventListener("click", closeEditModal);
  editCancelBtn.addEventListener("click", closeEditModal);
  editForm.addEventListener("submit", handleEditSubmit);
  editModal.addEventListener("click", (e) => {
    if (e.target === editModal) closeEditModal();
  });

  deleteBtn.addEventListener("click", openDeleteModal);
  deleteCloseBtn.addEventListener("click", closeDeleteModal);
  deleteCancelBtn.addEventListener("click", closeDeleteModal);
  deleteConfirmBtn.addEventListener("click", handleDeleteConfirm);
  deleteModal.addEventListener("click", (e) => {
    if (e.target === deleteModal) closeDeleteModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!editModal.classList.contains("hidden")) closeEditModal();
      if (!deleteModal.classList.contains("hidden")) closeDeleteModal();
    }
  });

  handleUrlNotice();
  loadProfilePage();
})();
