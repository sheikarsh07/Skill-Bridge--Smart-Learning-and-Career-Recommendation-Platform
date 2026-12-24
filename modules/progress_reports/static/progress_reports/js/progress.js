/* Member 4: Progress Tracking and Report Generation client script.
 * Connects directly to the Flask Blueprint API routes in modules/progress_reports/routes.py.
 */
(function () {
  "use strict";

  const API_BASE = "/api/progress-reports";
  const STUDENT_ID_KEY = "student_id";

  let activeStudentId = (document.body.dataset.studentId || "STU-001").trim();

  // Element references
  const statusBanner = document.getElementById("status-banner");
  const loadingIndicator = document.getElementById("loading-indicator");
  const studentForm = document.getElementById("student-switch-form");
  const studentInput = document.getElementById("student-id-input");
  const studentDatalist = document.getElementById("student-id-options");
  const activeStudentLabel = document.getElementById("active-student-label");

  const linkPrintable = document.getElementById("link-printable-report");
  const linkCsv = document.getElementById("link-download-csv");
  const linkPdf = document.getElementById("link-download-pdf");

  const kpiTotalCourses = document.getElementById("kpi-total-courses");
  const kpiCompletedCourses = document.getElementById("kpi-completed-courses");
  const kpiOngoingCourses = document.getElementById("kpi-ongoing-courses");
  const kpiPendingCourses = document.getElementById("kpi-pending-courses");
  const kpiAverageScore = document.getElementById("kpi-average-score");
  const kpiTotalAssessments = document.getElementById("kpi-total-assessments");
  const overallCompletionText = document.getElementById("overall-completion-text");
  const overallCompletionBar = document.getElementById("overall-completion-bar");
  const assessmentAvgPill = document.getElementById("assessment-avg-pill");

  const coursesList = document.getElementById("courses-list");
  const assessmentsTbody = document.getElementById("assessments-tbody");
  const reportHistoryTbody = document.getElementById("report-history-tbody");

  const addCourseForm = document.getElementById("add-course-form");
  const updateProgressForm = document.getElementById("update-progress-form");
  const addAssessmentForm = document.getElementById("add-assessment-form");
  const updateCourseSelect = document.getElementById("update-course-id");
  const assessmentCourseSelect = document.getElementById("assessment-course-id");

  const updateCompletionInput = document.getElementById("update-completion");
  const updateNotesInput = document.getElementById("update-notes");

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showMessage(message, type) {
    if (!statusBanner) return;
    statusBanner.textContent = message;
    statusBanner.className = "sb-alert sb-alert-" + (type || "info");
  }

  function setLoading(isLoading) {
    if (!loadingIndicator) return;
    loadingIndicator.classList.toggle("sb-hidden", !isLoading);
  }

  function setFormSubmitting(form, isSubmitting) {
    if (!form) return;
    const submitBtn = form.querySelector('button[type="submit"]');
    if (!submitBtn) return;
    submitBtn.disabled = isSubmitting;
    if (isSubmitting) {
      if (!submitBtn.dataset.originalLabel) {
        submitBtn.dataset.originalLabel = submitBtn.textContent;
      }
      submitBtn.textContent = "Saving...";
    } else if (submitBtn.dataset.originalLabel) {
      submitBtn.textContent = submitBtn.dataset.originalLabel;
    }
  }

  function updateExportLinks(studentId) {
    const encoded = encodeURIComponent(studentId);
    if (linkPrintable) linkPrintable.href = "/progress-reports/report?" + STUDENT_ID_KEY + "=" + encoded;
    if (linkCsv) linkCsv.href = API_BASE + "/report/csv?" + STUDENT_ID_KEY + "=" + encoded;
    if (linkPdf) linkPdf.href = API_BASE + "/report/pdf?" + STUDENT_ID_KEY + "=" + encoded;
    const navRec = document.getElementById("navRecommendationsLink");
    const navProg = document.getElementById("navProgressLink");
    if (navRec) navRec.href = "/recommendations?" + STUDENT_ID_KEY + "=" + encoded;
    if (navProg) navProg.href = "/progress-reports?" + STUDENT_ID_KEY + "=" + encoded;
  }

  function formatNumber(val, decimals) {
    const num = Number(val);
    if (!Number.isFinite(num)) return (0).toFixed(decimals);
    return num.toFixed(decimals);
  }

  async function apiRequest(url, options) {
    const response = await fetch(url, options);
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

  function renderSummary(dashboard) {
    kpiTotalCourses.textContent = dashboard.total_courses;
    kpiCompletedCourses.textContent = dashboard.completed_courses;
    kpiOngoingCourses.textContent = dashboard.ongoing_courses;
    kpiPendingCourses.textContent = dashboard.pending_courses;
    kpiAverageScore.textContent = formatNumber(dashboard.average_assessment_score, 2) + "%";
    kpiTotalAssessments.textContent = dashboard.total_assessments;
    activeStudentLabel.textContent = dashboard.student_id;

    const overall = Number(dashboard.overall_completion) || 0;
    overallCompletionText.textContent = formatNumber(overall, 2) + "%";
    overallCompletionBar.style.width = Math.max(0, Math.min(100, overall)) + "%";
    const track = overallCompletionBar.parentElement;
    if (track) track.setAttribute("aria-valuenow", String(overall));

    if (assessmentAvgPill) {
      assessmentAvgPill.textContent = formatNumber(dashboard.average_assessment_score, 2) + "%";
    }
  }

  function renderCourseSelectors(courses) {
    const prevUpdateId = updateCourseSelect.value;
    const prevAssessId = assessmentCourseSelect.value;

    const updateOptions = ['<option value="">-- Choose a course --</option>'];
    const assessOptions = ['<option value="">-- Choose a course --</option>'];

    courses.forEach(function (course) {
      const label = escapeHtml(course.course_name);
      const pct = formatNumber(course.completion_percentage, 1);
      updateOptions.push(
        '<option value="' + course.id + '">' + label + " (" + pct + "%)</option>"
      );
      assessOptions.push(
        '<option value="' + course.id + '">' + label + "</option>"
      );
    });

    updateCourseSelect.innerHTML = updateOptions.join("");
    assessmentCourseSelect.innerHTML = assessOptions.join("");

    if (courses.some(function (c) { return String(c.id) === prevUpdateId; })) {
      updateCourseSelect.value = prevUpdateId;
    }
    if (courses.some(function (c) { return String(c.id) === prevAssessId; })) {
      assessmentCourseSelect.value = prevAssessId;
    }
  }

  function renderCourses(courses, studentId) {
    if (!courses.length) {
      coursesList.innerHTML =
        '<div class="sb-empty-state">No courses recorded for <strong>' +
        escapeHtml(studentId) +
        "</strong> yet. Add a course below to start tracking progress.</div>";
      return;
    }

    coursesList.innerHTML = courses
      .map(function (course) {
        const statusLower = String(course.status || "Pending").toLowerCase();
        const codeHtml = course.course_code
          ? '<span class="sb-course-code">' + escapeHtml(course.course_code) + "</span>"
          : "";
        const skillHtml = course.target_skill
          ? " &middot; Target Skill: " + escapeHtml(course.target_skill)
          : "";
        const notesHtml = course.notes
          ? '<p class="sb-course-notes">' + escapeHtml(course.notes) + "</p>"
          : "";
        const pct = formatNumber(course.completion_percentage, 1);

        return (
          '<article class="sb-course-item" data-course-id="' + course.id + '">' +
            '<div class="sb-course-top">' +
              "<div>" +
                '<h3 class="sb-course-name">' + escapeHtml(course.course_name) + " " + codeHtml + "</h3>" +
                '<p class="sb-course-meta">' +
                  "Category: " + escapeHtml(course.category || "General") +
                  skillHtml +
                  " &middot; Assessments: " + escapeHtml(course.assessment_count) +
                  " &middot; Avg Score: " + formatNumber(course.average_score, 1) + "%" +
                "</p>" +
              "</div>" +
              '<div class="sb-course-right">' +
                '<span class="sb-badge sb-badge-' + escapeHtml(statusLower) + '">' + escapeHtml(course.status) + "</span>" +
                '<strong class="sb-course-pct">' + pct + "%</strong>" +
              "</div>" +
            "</div>" +
            '<div class="sb-progress-track">' +
              '<div class="sb-progress-fill sb-fill-' + escapeHtml(statusLower) + '" style="width: ' + Math.max(0, Math.min(100, Number(course.completion_percentage) || 0)) + '%;"></div>' +
            "</div>" +
            notesHtml +
            '<div class="sb-course-actions">' +
              '<button type="button" class="sb-btn sb-btn-sm sb-btn-secondary js-select-course" ' +
                'data-course-id="' + course.id + '" ' +
                'data-pct="' + escapeHtml(course.completion_percentage) + '" ' +
                'data-notes="' + escapeHtml(course.notes || "") + '">Update Progress</button>' +
              '<button type="button" class="sb-btn sb-btn-sm sb-btn-danger js-delete-course" ' +
                'data-course-id="' + course.id + '" ' +
                'data-course-name="' + escapeHtml(course.course_name) + '">Delete</button>' +
            "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  function renderAssessments(assessments) {
    if (!assessments.length) {
      assessmentsTbody.innerHTML =
        '<tr><td colspan="8" class="sb-table-empty">No assessments recorded yet.</td></tr>';
      return;
    }

    assessmentsTbody.innerHTML = assessments
      .map(function (item) {
        return (
          "<tr>" +
            "<td>" + escapeHtml(item.assessment_date) + "</td>" +
            "<td>" + escapeHtml(item.course_name) + "</td>" +
            "<td>" + escapeHtml(item.assessment_title) + "</td>" +
            '<td><span class="sb-tag">' + escapeHtml(item.assessment_type) + "</span></td>" +
            '<td class="sb-num">' + formatNumber(item.obtained_marks, 1) + " / " + formatNumber(item.total_marks, 1) + "</td>" +
            '<td class="sb-num"><strong>' + formatNumber(item.percentage, 2) + "%</strong></td>" +
            "<td>" + escapeHtml(item.remarks || "-") + "</td>" +
            '<td class="sb-num">' +
              '<button type="button" class="sb-btn sb-btn-sm sb-btn-danger js-delete-assessment" data-assessment-id="' + item.id + '">Delete</button>' +
            "</td>" +
          "</tr>"
        );
      })
      .join("");
  }

  function renderReportHistory(history) {
    if (!reportHistoryTbody) return;
    if (!history.length) {
      reportHistoryTbody.innerHTML =
        '<tr><td colspan="6" class="sb-table-empty">No reports exported yet.</td></tr>';
      return;
    }

    reportHistoryTbody.innerHTML = history
      .map(function (entry) {
        return (
          "<tr>" +
            "<td>" + escapeHtml(entry.generated_at) + "</td>" +
            '<td><span class="sb-tag sb-tag-format">' + escapeHtml(String(entry.report_format || "").toUpperCase()) + "</span></td>" +
            '<td class="sb-num">' + escapeHtml(entry.total_courses) + "</td>" +
            '<td class="sb-num">' + formatNumber(entry.overall_completion, 2) + "%</td>" +
            '<td class="sb-num">' + escapeHtml(entry.total_assessments) + "</td>" +
            '<td class="sb-num">' + formatNumber(entry.average_score, 2) + "%</td>" +
          "</tr>"
        );
      })
      .join("");
  }

  function renderStudentDatalist(students) {
    if (!studentDatalist) return;
    studentDatalist.innerHTML = students
      .map(function (sid) {
        return '<option value="' + escapeHtml(sid) + '"></option>';
      })
      .join("");
  }

  async function refreshDashboard(studentId, silent) {
    const encoded = encodeURIComponent(studentId);
    setLoading(true);
    try {
      const [dashboard, assessmentsPayload, historyPayload, studentsPayload] = await Promise.all([
        apiRequest(API_BASE + "/dashboard?" + STUDENT_ID_KEY + "=" + encoded),
        apiRequest(API_BASE + "/assessments?" + STUDENT_ID_KEY + "=" + encoded),
        apiRequest(API_BASE + "/report/history?" + STUDENT_ID_KEY + "=" + encoded),
        apiRequest(API_BASE + "/students"),
      ]);

      activeStudentId = dashboard.student_id;
      document.body.dataset.studentId = activeStudentId;
      studentInput.value = activeStudentId;
      updateExportLinks(activeStudentId);

      renderSummary(dashboard);
      renderCourses(dashboard.course_progress || [], activeStudentId);
      renderCourseSelectors(dashboard.course_progress || []);
      renderAssessments(assessmentsPayload.assessments || []);
      renderReportHistory(historyPayload.history || []);
      renderStudentDatalist(studentsPayload.students || []);

      if (window.history && window.history.replaceState) {
        window.history.replaceState(
          null,
          "",
          "/progress-reports?" + STUDENT_ID_KEY + "=" + encodeURIComponent(activeStudentId)
        );
      }

      if (!silent) {
        showMessage("Loaded progress data for " + activeStudentId + ".", "success");
      }
    } catch (err) {
      showMessage(err.message || "Failed to load dashboard data.", "error");
    } finally {
      setLoading(false);
    }
  }

  // Student switch handler
  if (studentForm) {
    studentForm.addEventListener("submit", function (event) {
      event.preventDefault();
      const candidate = studentInput.value.trim();
      if (!candidate) {
        showMessage("Please enter a valid Student ID.", "error");
        return;
      }
      refreshDashboard(candidate, false);
    });
  }

  // Add course handler
  if (addCourseForm) {
    addCourseForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const courseName = addCourseForm.course_name.value.trim();
      const completionRaw = addCourseForm.completion_percentage.value.trim();
      const completionVal = completionRaw === "" ? 0 : Number(completionRaw);

      if (!courseName) {
        showMessage("Course name is required.", "error");
        return;
      }
      if (!Number.isFinite(completionVal) || completionVal < 0 || completionVal > 100) {
        showMessage("Completion percentage must be between 0 and 100.", "error");
        return;
      }

      setFormSubmitting(addCourseForm, true);
      try {
        const created = await apiRequest(API_BASE + "/courses", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student_id: activeStudentId,
            course_name: courseName,
            course_code: addCourseForm.course_code.value.trim() || null,
            category: addCourseForm.category.value.trim() || "General",
            target_skill: addCourseForm.target_skill.value.trim() || null,
            completion_percentage: completionVal,
            notes: addCourseForm.notes.value.trim(),
          }),
        });
        addCourseForm.reset();
        addCourseForm.category.value = "General";
        addCourseForm.completion_percentage.value = "0";
        await refreshDashboard(activeStudentId, true);
        showMessage("Added course \"" + created.course_name + "\" (" + created.status + ").", "success");
      } catch (err) {
        showMessage(err.message || "Could not add course.", "error");
      } finally {
        setFormSubmitting(addCourseForm, false);
      }
    });
  }

  // Update progress handler
  if (updateProgressForm) {
    updateProgressForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const courseId = updateCourseSelect.value;
      const pctRaw = updateCompletionInput.value.trim();
      const pctVal = Number(pctRaw);

      if (!courseId) {
        showMessage("Please select a course to update.", "error");
        return;
      }
      if (pctRaw === "" || !Number.isFinite(pctVal) || pctVal < 0 || pctVal > 100) {
        showMessage("Completion percentage must be between 0 and 100.", "error");
        return;
      }

      const payload = {
        student_id: activeStudentId,
        completion_percentage: pctVal,
      };
      const notesVal = updateNotesInput.value.trim();
      if (notesVal !== "") {
        payload.notes = notesVal;
      }

      setFormSubmitting(updateProgressForm, true);
      try {
        const updated = await apiRequest(API_BASE + "/courses/" + encodeURIComponent(courseId), {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        updateProgressForm.reset();
        await refreshDashboard(activeStudentId, true);
        showMessage(
          "Updated \"" + updated.course_name + "\" to " + formatNumber(updated.completion_percentage, 1) + "% (" + updated.status + ").",
          "success"
        );
      } catch (err) {
        showMessage(err.message || "Could not update course progress.", "error");
      } finally {
        setFormSubmitting(updateProgressForm, false);
      }
    });
  }

  // Add assessment handler
  if (addAssessmentForm) {
    addAssessmentForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const courseId = assessmentCourseSelect.value;
      const title = addAssessmentForm.assessment_title.value.trim();
      const obtainedRaw = addAssessmentForm.obtained_marks.value.trim();
      const totalRaw = addAssessmentForm.total_marks.value.trim();
      const obtained = Number(obtainedRaw);
      const total = Number(totalRaw);

      if (!courseId) {
        showMessage("Please select a course for the assessment.", "error");
        return;
      }
      if (!title) {
        showMessage("Assessment title is required.", "error");
        return;
      }
      if (totalRaw === "" || !Number.isFinite(total) || total <= 0) {
        showMessage("Total marks must be greater than 0.", "error");
        return;
      }
      if (obtainedRaw === "" || !Number.isFinite(obtained) || obtained < 0) {
        showMessage("Obtained marks cannot be negative.", "error");
        return;
      }
      if (obtained > total) {
        showMessage("Obtained marks cannot exceed total marks.", "error");
        return;
      }

      setFormSubmitting(addAssessmentForm, true);
      try {
        const created = await apiRequest(API_BASE + "/assessments", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student_id: activeStudentId,
            course_id: Number(courseId),
            assessment_title: title,
            assessment_type: addAssessmentForm.assessment_type.value || "Quiz",
            obtained_marks: obtained,
            total_marks: total,
            assessment_date: addAssessmentForm.assessment_date.value || null,
            remarks: addAssessmentForm.remarks.value.trim(),
          }),
        });
        addAssessmentForm.reset();
        await refreshDashboard(activeStudentId, true);
        showMessage(
          "Recorded \"" + created.assessment_title + "\" (" + formatNumber(created.percentage, 2) + "%).",
          "success"
        );
      } catch (err) {
        showMessage(err.message || "Could not record assessment.", "error");
      } finally {
        setFormSubmitting(addAssessmentForm, false);
      }
    });
  }

  // Delegated actions for course cards (Update quick-fill & Delete)
  if (coursesList) {
    coursesList.addEventListener("click", async function (event) {
      const selectBtn = event.target.closest(".js-select-course");
      if (selectBtn) {
        updateCourseSelect.value = selectBtn.dataset.courseId || "";
        updateCompletionInput.value = selectBtn.dataset.pct || "";
        updateNotesInput.value = selectBtn.dataset.notes || "";
        updateProgressForm.scrollIntoView({ behavior: "smooth", block: "center" });
        updateCompletionInput.focus();
        return;
      }

      const deleteBtn = event.target.closest(".js-delete-course");
      if (deleteBtn) {
        const courseId = deleteBtn.dataset.courseId;
        const courseName = deleteBtn.dataset.courseName || "this course";
        if (!window.confirm("Delete \"" + courseName + "\" and all its assessments?")) {
          return;
        }
        deleteBtn.disabled = true;
        try {
          await apiRequest(
            API_BASE + "/courses/" + encodeURIComponent(courseId) + "?" + STUDENT_ID_KEY + "=" + encodeURIComponent(activeStudentId),
            { method: "DELETE" }
          );
          await refreshDashboard(activeStudentId, true);
          showMessage("Deleted course \"" + courseName + "\".", "success");
        } catch (err) {
          showMessage(err.message || "Could not delete course.", "error");
          deleteBtn.disabled = false;
        }
      }
    });
  }

  // Delegated action for deleting assessments
  if (assessmentsTbody) {
    assessmentsTbody.addEventListener("click", async function (event) {
      const deleteBtn = event.target.closest(".js-delete-assessment");
      if (!deleteBtn) return;
      const assessmentId = deleteBtn.dataset.assessmentId;
      if (!window.confirm("Delete this assessment record?")) {
        return;
      }
      deleteBtn.disabled = true;
      try {
        await apiRequest(API_BASE + "/assessments/" + encodeURIComponent(assessmentId), {
          method: "DELETE",
        });
        await refreshDashboard(activeStudentId, true);
        showMessage("Assessment deleted.", "success");
      } catch (err) {
        showMessage(err.message || "Could not delete assessment.", "error");
        deleteBtn.disabled = false;
      }
    });
  }

  // Refresh history slightly after clicking CSV/PDF download links
  [linkCsv, linkPdf, linkPrintable].forEach(function (linkEl) {
    if (!linkEl) return;
    linkEl.addEventListener("click", function () {
      window.setTimeout(function () {
        refreshDashboard(activeStudentId, true);
      }, 900);
    });
  });
})();
